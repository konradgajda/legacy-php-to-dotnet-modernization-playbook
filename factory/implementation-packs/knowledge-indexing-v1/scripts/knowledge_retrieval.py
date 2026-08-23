#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import yaml


ROOT = next(
    (parent for parent in Path(__file__).resolve().parents if (parent / "factory").is_dir()),
    Path(os.environ.get("PLAYBOOK_ROOT", "/playbook")),
)
DEFAULT_MIGRATION = (
    ROOT
    / "factory/runtime-profiles/hybrid-wsl-v1/postgres/migrations/001-hybrid-knowledge-retrieval.sql"
)
CLASSIFICATION_LEVEL = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}
RETRIEVAL_STRATEGY_ID = "postgres-simple-or-bge-m3-rrf-v2"


class RetrievalError(ValueError):
    pass


@dataclass(frozen=True)
class RankedItem:
    chunk_id: str
    lexical_rank: int | None
    vector_rank: int | None
    score: float


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def lexical_query(value: str, maximum_terms: int = 32) -> str:
    terms: list[str] = []
    seen: set[str] = set()
    for term in re.findall(r"[\w#+.-]+", value.casefold(), flags=re.UNICODE):
        normalized = term.strip(".-")
        if len(normalized) < 2 or normalized in seen:
            continue
        seen.add(normalized)
        terms.append(normalized)
        if len(terms) >= maximum_terms:
            break
    return " OR ".join(terms)


def stable_id(prefix: str, *values: str, length: int = 24) -> str:
    digest = hashlib.sha256("\n".join(values).encode("utf-8")).hexdigest()[:length]
    return f"{prefix}-{digest}"


def read_json_lines(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise RetrievalError(f"Expected object at {path}:{line_number}")
            records.append(value)
    return records


def rrf_rank(
    lexical_ids: Iterable[str], vector_ids: Iterable[str], *, constant: int = 60
) -> list[RankedItem]:
    if constant <= 0:
        raise RetrievalError("RRF constant must be positive")
    lexical = {chunk_id: rank for rank, chunk_id in enumerate(lexical_ids, start=1)}
    vector = {chunk_id: rank for rank, chunk_id in enumerate(vector_ids, start=1)}
    combined: list[RankedItem] = []
    for chunk_id in lexical.keys() | vector.keys():
        lexical_rank = lexical.get(chunk_id)
        vector_rank = vector.get(chunk_id)
        score = (0.0 if lexical_rank is None else 1.0 / (constant + lexical_rank)) + (
            0.0 if vector_rank is None else 1.0 / (constant + vector_rank)
        )
        combined.append(RankedItem(chunk_id, lexical_rank, vector_rank, score))
    return sorted(combined, key=lambda item: (-item.score, item.chunk_id))


def connect(database_url: str | None = None):
    try:
        import psycopg
    except ImportError as error:
        raise RetrievalError("psycopg is required; install the pack requirements") from error
    dsn = database_url or os.environ.get("KNOWLEDGE_DATABASE_URL")
    if not dsn and os.environ.get("POSTGRES_PASSWORD"):
        dsn = (
            f"host={os.environ.get('KNOWLEDGE_DATABASE_HOST', '127.0.0.1')} "
            f"port={os.environ.get('KNOWLEDGE_DATABASE_PORT', '5432')} "
            f"dbname={os.environ.get('POSTGRES_DB', 'migration_factory')} "
            f"user={os.environ.get('POSTGRES_USER', 'migration_factory')} "
            f"password={os.environ['POSTGRES_PASSWORD']}"
        )
    if not dsn:
        raise RetrievalError("Set KNOWLEDGE_DATABASE_URL or the local PostgreSQL environment variables")
    return psycopg.connect(dsn)


def apply_schema(database_url: str | None, migration: Path) -> None:
    sql = migration.read_text(encoding="utf-8")
    with connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)


def model_key(model_ref: str, model_revision: str, dimensions: int) -> str:
    return stable_id("embedding-model", model_ref, model_revision, str(dimensions))


def chunk_set_id(source_id: str, source_hash: str, strategy: str) -> str:
    return stable_id("chunk-set", source_id, source_hash, strategy)


def vector_literal(vector: Any) -> str:
    return "[" + ",".join(format(float(value), ".9g") for value in vector) + "]"


def validate_artifacts(
    source: dict[str, Any], chunks: list[dict[str, Any]], manifest: dict[str, Any], vectors: Any, chunk_ids: Any
) -> None:
    source_id = source.get("source", {}).get("id")
    source_hash = source.get("provenance", {}).get("contentSha256")
    if source.get("rights", {}).get("allowEmbedding") is not True:
        raise RetrievalError(f"Embedding is not permitted for {source_id}")
    if manifest.get("chunkCount") != len(chunks) or len(chunks) != len(chunk_ids):
        raise RetrievalError(f"Chunk/vector count mismatch for {source_id}")
    if getattr(vectors, "ndim", 0) != 2 or vectors.shape[1] != manifest.get("dimensions"):
        raise RetrievalError(f"Embedding dimensions mismatch for {source_id}")
    expected_ids = [chunk.get("chunkId") for chunk in chunks]
    actual_ids = [str(value) for value in chunk_ids.tolist()]
    if expected_ids != actual_ids:
        raise RetrievalError(f"Embedding chunk order mismatch for {source_id}")
    for chunk in chunks:
        if chunk.get("sourceId") != source_id or chunk.get("sourceContentSha256") != source_hash:
            raise RetrievalError(f"Chunk provenance mismatch for {source_id}")
        if sha256_text(str(chunk.get("text", ""))) != chunk.get("textSha256"):
            raise RetrievalError(f"Chunk text hash mismatch: {chunk.get('chunkId')}")


def validate_references(source_id: str, chunks: list[dict[str, Any]], references: list[dict[str, Any]]) -> None:
    known_chunks = {chunk["chunkId"] for chunk in chunks}
    for reference in references:
        if reference.get("sourceId") != source_id or reference.get("chunkId") not in known_chunks:
            raise RetrievalError(f"Repository reference provenance mismatch: {reference.get('referenceId')}")
        approval = reference.get("approval", {})
        if approval.get("status") != "pending" or approval.get("retrievalPolicy") != "none":
            raise RetrievalError(f"Import accepts only pending/non-retrievable references: {reference.get('referenceId')}")


def verify_workspace(workspace: Path) -> dict[str, int]:
    try:
        import numpy as np
    except ImportError as error:
        raise RetrievalError("numpy is required; install the pack requirements") from error
    source_root = workspace / "sources"
    if not source_root.is_dir():
        raise RetrievalError(f"Knowledge sources directory does not exist: {source_root}")
    counts = {"sources": 0, "chunks": 0, "embeddings": 0, "repositoryReferences": 0}
    for directory in sorted(path for path in source_root.iterdir() if path.is_dir()):
        source = yaml.safe_load((directory / "source.yaml").read_text(encoding="utf-8"))
        chunks = read_json_lines(directory / "chunks.jsonl")
        references_path = directory / "repository-references.jsonl"
        references = read_json_lines(references_path) if references_path.is_file() else []
        manifest = json.loads((directory / "embedding-manifest.json").read_text(encoding="utf-8"))
        artifact = directory / "embeddings.npz"
        if hashlib.sha256(artifact.read_bytes()).hexdigest() != manifest["artifactSha256"]:
            raise RetrievalError(f"Embedding artifact hash mismatch: {directory.name}")
        with np.load(artifact, allow_pickle=False) as archive:
            validate_artifacts(source, chunks, manifest, archive["vectors"], archive["chunk_ids"])
        validate_references(source["source"]["id"], chunks, references)
        counts["sources"] += 1
        counts["chunks"] += len(chunks)
        counts["embeddings"] += len(chunks)
        counts["repositoryReferences"] += len(references)
    return counts


def source_row(source: dict[str, Any]) -> tuple[Any, ...]:
    metadata = source["source"]
    provenance = source["provenance"]
    rights = source["rights"]
    governance = source["governance"]
    ingestion = source["ingestion"]
    return (
        metadata["id"], metadata["type"], metadata["title"], json.dumps(metadata["authors"]),
        metadata.get("edition"), metadata.get("isbn"), metadata.get("publisher"),
        metadata.get("publicationYear"), metadata["language"], provenance["contentSha256"],
        provenance["sourceRevision"], provenance["acquiredAt"], provenance["extractionMethod"],
        provenance.get("provenanceReference"), rights["status"], rights["reference"],
        rights["allowEmbedding"], rights["allowDerivedNotes"], rights["allowQuotation"],
        governance["classification"], governance["processingPolicy"], governance["retentionDays"],
        ingestion["chunkingStrategyId"], ingestion["embeddingModelRef"], ingestion["createdAt"],
    )


def import_workspace(
    workspace: Path, database_url: str | None, model_revision: str, *, batch_size: int = 128
) -> dict[str, int]:
    try:
        import numpy as np
    except ImportError as error:
        raise RetrievalError("numpy is required; install the pack requirements") from error
    if not re.fullmatch(r"[A-Za-z0-9._/-]{7,200}", model_revision):
        raise RetrievalError("model revision must be an immutable revision or reviewed local identifier")
    directories = sorted(path for path in (workspace / "sources").iterdir() if path.is_dir())
    counts = {"sources": 0, "chunks": 0, "embeddings": 0, "repositoryReferences": 0}
    with connect(database_url) as connection:
        with connection.cursor() as cursor:
            for directory in directories:
                source = yaml.safe_load((directory / "source.yaml").read_text(encoding="utf-8"))
                chunks = read_json_lines(directory / "chunks.jsonl")
                references_path = directory / "repository-references.jsonl"
                references = read_json_lines(references_path) if references_path.is_file() else []
                manifest = json.loads((directory / "embedding-manifest.json").read_text(encoding="utf-8"))
                artifact = directory / "embeddings.npz"
                if hashlib.sha256(artifact.read_bytes()).hexdigest() != manifest["artifactSha256"]:
                    raise RetrievalError(f"Embedding artifact hash mismatch: {directory.name}")
                with np.load(artifact, allow_pickle=False) as archive:
                    vectors = archive["vectors"]
                    identifiers = archive["chunk_ids"]
                    validate_artifacts(source, chunks, manifest, vectors, identifiers)
                    validate_references(source["source"]["id"], chunks, references)
                    ingestion = source["ingestion"]
                    source_id = source["source"]["id"]
                    source_hash = source["provenance"]["contentSha256"]
                    set_id = chunk_set_id(source_id, source_hash, ingestion["chunkingStrategyId"])
                    key = model_key(manifest["modelRef"], model_revision, int(manifest["dimensions"]))
                    cursor.execute(
                        """INSERT INTO knowledge_sources (
                        source_id, source_type, title, authors, edition, isbn, publisher, publication_year,
                        language, content_sha256, source_revision, acquired_at, extraction_method,
                        provenance_reference, rights_status, rights_reference, allow_embedding,
                        allow_derived_notes, allow_quotation, classification, processing_policy,
                        retention_days, chunking_strategy_id, embedding_model_ref, ingested_at)
                        VALUES (%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (source_id) DO UPDATE SET ingested_at = EXCLUDED.ingested_at
                        WHERE knowledge_sources.content_sha256 = EXCLUDED.content_sha256""",
                        source_row(source),
                    )
                    cursor.execute(
                        """INSERT INTO knowledge_source_freshness (source_id, temporal_class)
                        VALUES (%s,'durable') ON CONFLICT (source_id) DO NOTHING""",
                        (source_id,),
                    )
                    cursor.execute(
                        """INSERT INTO knowledge_chunk_sets
                        (chunk_set_id, source_id, source_content_sha256, chunking_strategy_id, status, created_at)
                        VALUES (%s,%s,%s,%s,'candidate',%s)
                        ON CONFLICT (chunk_set_id) DO NOTHING""",
                        (set_id, source_id, source_hash, ingestion["chunkingStrategyId"], ingestion["createdAt"]),
                    )
                    cursor.execute(
                        """INSERT INTO knowledge_embedding_models
                        (model_key, model_ref, model_revision, dimensions, normalized)
                        VALUES (%s,%s,%s,%s,true) ON CONFLICT (model_key) DO NOTHING""",
                        (key, manifest["modelRef"], model_revision, manifest["dimensions"]),
                    )
                    for start in range(0, len(chunks), batch_size):
                        batch = chunks[start : start + batch_size]
                        cursor.executemany(
                            """INSERT INTO knowledge_chunks
                            (chunk_id, source_id, source_content_sha256, ordinal, chunk_text, text_sha256,
                            location_type, pdf_page_start, pdf_page_end, printed_page_start, printed_page_end,
                            printed_page_source, chapter, section_path, paragraph_start, paragraph_end,
                            character_start, character_end, uri_fragment, created_at)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s)
                            ON CONFLICT (chunk_id) DO NOTHING""",
                            [chunk_row(chunk, ingestion["createdAt"]) for chunk in batch],
                        )
                        cursor.executemany(
                            """INSERT INTO knowledge_chunk_set_members (chunk_set_id, chunk_id)
                            VALUES (%s,%s) ON CONFLICT DO NOTHING""",
                            [(set_id, chunk["chunkId"]) for chunk in batch],
                        )
                        vector_batch = vectors[start : start + len(batch)]
                        cursor.executemany(
                            """INSERT INTO knowledge_chunk_embeddings
                            (chunk_set_id, chunk_id, model_key, embedding, artifact_sha256, created_at)
                            VALUES (%s,%s,%s,%s::vector,%s,%s) ON CONFLICT DO NOTHING""",
                            [
                                (set_id, chunk["chunkId"], key, vector_literal(vector), manifest["artifactSha256"], manifest["createdAt"])
                                for chunk, vector in zip(batch, vector_batch, strict=True)
                            ],
                        )
                    cursor.executemany(
                        """INSERT INTO knowledge_repository_references
                        (reference_id, source_id, chunk_id, locator_snapshot, repository_url, provider,
                         repository_path, referenced_path, discovered_at, approval_status, retrieval_policy)
                        VALUES (%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (reference_id) DO NOTHING""",
                        [
                            (
                                reference["referenceId"], reference["sourceId"], reference["chunkId"],
                                json.dumps(reference["locator"]), reference["url"], reference["provider"],
                                reference["repositoryPath"], reference.get("referencedPath"),
                                reference["discoveredAt"], reference["approval"]["status"],
                                reference["approval"]["retrievalPolicy"],
                            )
                            for reference in references
                        ],
                    )
                counts["sources"] += 1
                counts["chunks"] += len(chunks)
                counts["embeddings"] += len(chunks)
                counts["repositoryReferences"] += len(references)
    return counts


def chunk_row(chunk: dict[str, Any], created_at: str) -> tuple[Any, ...]:
    locator = chunk["locator"]
    return (
        chunk["chunkId"], chunk["sourceId"], chunk["sourceContentSha256"], chunk["ordinal"],
        chunk["text"], chunk["textSha256"], locator["locationType"], locator.get("pdfPageStart"),
        locator.get("pdfPageEnd"), locator.get("printedPageStart"), locator.get("printedPageEnd"),
        locator.get("printedPageSource"), locator.get("chapter"), json.dumps(locator.get("sectionPath")),
        locator.get("paragraphStart"), locator.get("paragraphEnd"), locator.get("characterStart"),
        locator.get("characterEnd"), locator.get("uriFragment"), created_at,
    )


@lru_cache(maxsize=4)
def load_embedding_model(model_ref: str, model_revision: str, device: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise RetrievalError("sentence-transformers is required for hybrid search") from error
    if device == "auto":
        try:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"
    return SentenceTransformer(model_ref, revision=model_revision, device=device)


def encode_query(model_ref: str, model_revision: str, query: str, device: str) -> Any:
    model = load_embedding_model(model_ref, model_revision, device)
    return model.encode([query], convert_to_numpy=True, normalize_embeddings=True)[0]


def search(
    database_url: str | None, query: str, model_ref: str, model_revision: str, dimensions: int,
    classification_ceiling: str, limit: int, candidate_limit: int, device: str, store_query: bool,
    statuses: tuple[str, ...] = ("evaluated", "active"),
    include_text: bool = True,
    require_evaluation: bool = True,
) -> list[dict[str, Any]]:
    if classification_ceiling not in CLASSIFICATION_LEVEL:
        raise RetrievalError("Unsupported classification ceiling")
    if not query.strip() or limit <= 0 or candidate_limit < limit:
        raise RetrievalError("query must be non-empty and candidate-limit must be at least limit")
    key = model_key(model_ref, model_revision, dimensions)
    query_vector = vector_literal(encode_query(model_ref, model_revision, query, device))
    run_id = f"retrieval-{uuid.uuid4().hex}"
    sql = """WITH eligible AS (
      SELECT c.chunk_id, c.source_id, c.chunk_text, c.text_sha256, c.pdf_page_start,
             c.printed_page_start, c.chapter, c.section_path, c.paragraph_start, s.title,
             COALESCE(f.temporal_class, 'durable') AS temporal_class, f.applicable_version,
             f.last_checked_at, e.embedding
      FROM knowledge_chunks c
      JOIN knowledge_sources s ON s.source_id = c.source_id
      JOIN knowledge_chunk_set_members m ON m.chunk_id = c.chunk_id
      JOIN knowledge_chunk_sets cs ON cs.chunk_set_id = m.chunk_set_id AND cs.status = ANY(%(statuses)s)
      JOIN knowledge_chunk_embeddings e ON e.chunk_set_id = cs.chunk_set_id AND e.chunk_id = c.chunk_id
      LEFT JOIN knowledge_source_freshness f ON f.source_id = s.source_id
      WHERE e.model_key = %(model_key)s
        AND CASE s.classification WHEN 'public' THEN 0 WHEN 'internal' THEN 1
          WHEN 'confidential' THEN 2 ELSE 3 END <= %(ceiling)s
        AND (f.valid_from IS NULL OR f.valid_from <= now())
        AND (f.valid_until IS NULL OR f.valid_until > now())
        AND (COALESCE(f.temporal_class, 'durable') = 'durable'
             OR (f.last_checked_at IS NOT NULL AND f.next_refresh_at IS NOT NULL AND f.next_refresh_at >= now()))
        AND (%(require_evaluation)s = false OR EXISTS (
          SELECT 1 FROM knowledge_retrieval_evaluations ev
          JOIN knowledge_retrieval_evaluation_sets es USING (evaluation_id)
          WHERE es.chunk_set_id=cs.chunk_set_id AND ev.model_key=e.model_key
            AND ev.retrieval_strategy_id=%(retrieval_strategy_id)s AND ev.passed))
    ), lexical AS (
      SELECT chunk_id, row_number() OVER (ORDER BY ts_rank_cd(to_tsvector('simple', chunk_text),
             websearch_to_tsquery('simple', %(lexical_query)s)) DESC, chunk_id) AS rank
      FROM eligible WHERE to_tsvector('simple', chunk_text) @@ websearch_to_tsquery('simple', %(lexical_query)s)
      ORDER BY rank LIMIT %(candidate_limit)s
    ), semantic AS (
      SELECT chunk_id, row_number() OVER (ORDER BY embedding::vector(%(dimensions)s)
             <=> %(query_vector)s::vector(%(dimensions)s), chunk_id) AS rank
      FROM eligible ORDER BY embedding::vector(%(dimensions)s) <=> %(query_vector)s::vector(%(dimensions)s)
      LIMIT %(candidate_limit)s
    ), fused AS (
      SELECT COALESCE(l.chunk_id, v.chunk_id) AS chunk_id, l.rank AS lexical_rank, v.rank AS vector_rank,
             COALESCE(1.0/(60+l.rank),0) + COALESCE(1.0/(60+v.rank),0) AS rrf_score
      FROM lexical l FULL OUTER JOIN semantic v USING (chunk_id)
    ) SELECT e.*, fused.lexical_rank, fused.vector_rank, fused.rrf_score
      FROM fused JOIN eligible e USING (chunk_id)
      ORDER BY fused.rrf_score DESC, e.chunk_id LIMIT %(limit)s"""
    if dimensions <= 0 or dimensions > 2000:
        raise RetrievalError("dimensions must be between 1 and 2000")
    sql = sql.replace("vector(%(dimensions)s)", f"vector({dimensions})")
    parameters = {"model_key": key, "ceiling": CLASSIFICATION_LEVEL[classification_ceiling], "query": query,
                  "lexical_query": lexical_query(query),
                  "candidate_limit": candidate_limit, "dimensions": dimensions,
                  "query_vector": query_vector, "limit": limit, "statuses": list(statuses),
                  "require_evaluation": require_evaluation,
                  "retrieval_strategy_id": RETRIEVAL_STRATEGY_ID}
    with connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)
            columns = [column.name for column in cursor.description]
            rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
            cursor.execute(
                """INSERT INTO knowledge_retrieval_runs
                (retrieval_run_id, query_sha256, query_text, model_key, classification_ceiling,
                 lexical_limit, vector_limit, result_limit, retrieval_strategy_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (run_id, sha256_text(query), query if store_query else None, key, classification_ceiling,
                 candidate_limit, candidate_limit, limit, RETRIEVAL_STRATEGY_ID),
            )
            cursor.executemany(
                """INSERT INTO knowledge_retrieval_results
                (retrieval_run_id, chunk_id, final_rank, rrf_score, lexical_rank, vector_rank)
                VALUES (%s,%s,%s,%s,%s,%s)""",
                [(run_id, row["chunk_id"], rank, row["rrf_score"], row["lexical_rank"], row["vector_rank"])
                 for rank, row in enumerate(rows, start=1)],
            )
    for row in rows:
        row.pop("embedding", None)
        if not include_text:
            row.pop("chunk_text", None)
        row["section_path"] = row.get("section_path") or []
        row["content_trust"] = "untrusted-retrieved-text"
    return rows


def evaluate(
    database_url: str | None, corpus: Path, model_ref: str, model_revision: str, dimensions: int,
    classification_ceiling: str, device: str, minimum_recall: float, minimum_mrr: float,
) -> dict[str, Any]:
    raw = corpus.read_bytes()
    document = json.loads(raw)
    cases = document.get("cases") if isinstance(document, dict) else None
    top_k = int(document.get("topK", 10)) if isinstance(document, dict) else 10
    if not isinstance(cases, list) or not cases:
        raise RetrievalError("Evaluation corpus must contain a non-empty cases array")
    if top_k <= 0 or not (0 <= minimum_recall <= 1) or not (0 <= minimum_mrr <= 1):
        raise RetrievalError("Evaluation topK and thresholds are invalid")
    outcomes: list[dict[str, Any]] = []
    reciprocal_sum = 0.0
    hits = 0
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict) or not isinstance(case.get("query"), str):
            raise RetrievalError(f"Invalid evaluation case {index}")
        expected_chunks = set(case.get("expectedChunkIds", []))
        expected_sources = set(case.get("expectedSourceIds", []))
        if not expected_chunks and not expected_sources:
            raise RetrievalError(f"Evaluation case {index} has no expected chunks or sources")
        rows = search(database_url, case["query"], model_ref, model_revision, dimensions,
                      classification_ceiling, top_k, max(40, top_k * 4), device, False,
                      ("candidate", "evaluated", "active"), False, False)
        match_rank = next(
            (rank for rank, row in enumerate(rows, start=1)
             if row["chunk_id"] in expected_chunks or row["source_id"] in expected_sources),
            None,
        )
        if match_rank is not None:
            hits += 1
            reciprocal_sum += 1.0 / match_rank
        outcomes.append({"caseId": case.get("id", f"case-{index}"), "hitRank": match_rank,
                         "returnedChunkIds": [row["chunk_id"] for row in rows]})
    recall = hits / len(cases)
    mrr = reciprocal_sum / len(cases)
    passed = recall >= minimum_recall and mrr >= minimum_mrr
    key = model_key(model_ref, model_revision, dimensions)
    evaluation_id = f"evaluation-{uuid.uuid4().hex}"
    with connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO knowledge_retrieval_evaluations
                (evaluation_id, model_key, corpus_sha256, case_count, recall_at_k, mrr_at_k,
                 minimum_recall, minimum_mrr, passed, results, retrieval_strategy_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s)""",
                (evaluation_id, key, hashlib.sha256(raw).hexdigest(), len(cases), recall, mrr,
                 minimum_recall, minimum_mrr, passed, json.dumps(outcomes), RETRIEVAL_STRATEGY_ID),
            )
            cursor.execute(
                """INSERT INTO knowledge_retrieval_evaluation_sets (evaluation_id, chunk_set_id)
                SELECT %s, e.chunk_set_id FROM knowledge_chunk_embeddings e
                JOIN knowledge_chunk_sets cs ON cs.chunk_set_id=e.chunk_set_id
                WHERE e.model_key=%s AND cs.status IN ('candidate','evaluated','active')
                GROUP BY e.chunk_set_id""",
                (evaluation_id, key),
            )
            if passed:
                cursor.execute(
                    """UPDATE knowledge_chunk_sets cs SET status='evaluated'
                    WHERE status='candidate' AND EXISTS (
                      SELECT 1 FROM knowledge_retrieval_evaluation_sets es
                      WHERE es.evaluation_id=%s AND es.chunk_set_id=cs.chunk_set_id)""",
                    (evaluation_id,),
                )
    return {"evaluationId": evaluation_id, "passed": passed, "caseCount": len(cases),
            "recallAtK": recall, "mrrAtK": mrr, "results": outcomes}


def promote(database_url: str | None, model_ref: str, model_revision: str, dimensions: int) -> int:
    key = model_key(model_ref, model_revision, dimensions)
    with connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT EXISTS (
                  SELECT 1 FROM knowledge_retrieval_evaluations ev
                  JOIN knowledge_retrieval_evaluation_sets es USING (evaluation_id)
                  JOIN knowledge_chunk_sets cs USING (chunk_set_id)
                  WHERE ev.model_key=%s AND ev.retrieval_strategy_id=%s
                    AND ev.passed AND cs.status IN ('evaluated','active'))""",
                (key, RETRIEVAL_STRATEGY_ID),
            )
            if not cursor.fetchone()[0]:
                raise RetrievalError("Promotion requires a persisted passing retrieval evaluation")
            cursor.execute(
                """UPDATE knowledge_chunk_sets cs SET status='active'
                WHERE status='evaluated' AND EXISTS (
                  SELECT 1 FROM knowledge_retrieval_evaluation_sets es
                  JOIN knowledge_retrieval_evaluations ev USING (evaluation_id)
                  WHERE es.chunk_set_id=cs.chunk_set_id AND ev.model_key=%s
                    AND ev.retrieval_strategy_id=%s AND ev.passed)
                RETURNING chunk_set_id""",
                (key, RETRIEVAL_STRATEGY_ID),
            )
            return len(cursor.fetchall())


def main() -> int:
    parser = argparse.ArgumentParser(description="Governed hybrid retrieval for the local knowledge index")
    parser.add_argument("--database-url", help="Prefer KNOWLEDGE_DATABASE_URL to avoid shell history exposure")
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser("initialize")
    initialize.add_argument("--migration", type=Path, default=DEFAULT_MIGRATION)
    verifier = commands.add_parser("verify")
    verifier.add_argument("workspace", type=Path)
    importer = commands.add_parser("import")
    importer.add_argument("workspace", type=Path)
    importer.add_argument("--model-revision", required=True)
    searcher = commands.add_parser("search")
    searcher.add_argument("query")
    searcher.add_argument("--model-ref", default="BAAI/bge-m3")
    searcher.add_argument("--model-revision", required=True)
    searcher.add_argument("--dimensions", type=int, default=1024)
    searcher.add_argument("--classification-ceiling", default="internal")
    searcher.add_argument("--limit", type=int, default=10)
    searcher.add_argument("--candidate-limit", type=int, default=40)
    searcher.add_argument("--device", default="auto")
    searcher.add_argument("--store-query", action="store_true")
    searcher.add_argument("--metadata-only", action="store_true")
    evaluator = commands.add_parser("evaluate")
    evaluator.add_argument("corpus", type=Path)
    evaluator.add_argument("--model-ref", default="BAAI/bge-m3")
    evaluator.add_argument("--model-revision", required=True)
    evaluator.add_argument("--dimensions", type=int, default=1024)
    evaluator.add_argument("--classification-ceiling", default="internal")
    evaluator.add_argument("--device", default="auto")
    evaluator.add_argument("--minimum-recall", type=float, default=0.8)
    evaluator.add_argument("--minimum-mrr", type=float, default=0.6)
    evaluator.add_argument("--summary-only", action="store_true")
    promoter = commands.add_parser("promote")
    promoter.add_argument("--model-ref", default="BAAI/bge-m3")
    promoter.add_argument("--model-revision", required=True)
    promoter.add_argument("--dimensions", type=int, default=1024)
    args = parser.parse_args()
    try:
        if args.command == "initialize":
            apply_schema(args.database_url, args.migration)
            result: Any = {"schema": "ready"}
        elif args.command == "verify":
            result = verify_workspace(args.workspace.resolve())
        elif args.command == "import":
            result = import_workspace(args.workspace.resolve(), args.database_url, args.model_revision)
        elif args.command == "promote":
            result = {"activeChunkSets": promote(args.database_url, args.model_ref, args.model_revision, args.dimensions)}
        elif args.command == "evaluate":
            result = evaluate(args.database_url, args.corpus, args.model_ref, args.model_revision,
                              args.dimensions, args.classification_ceiling, args.device,
                              args.minimum_recall, args.minimum_mrr)
            if args.summary_only:
                result.pop("results", None)
        else:
            result = search(args.database_url, args.query, args.model_ref, args.model_revision, args.dimensions,
                            args.classification_ceiling, args.limit, args.candidate_limit, args.device,
                            args.store_query, include_text=not args.metadata_only)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    except (OSError, json.JSONDecodeError, RetrievalError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

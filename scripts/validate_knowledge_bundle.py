#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker, RefResolver


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "factory/schemas"


def load_document(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ValueError(f"Cannot load {path}: {error}") from error


def load_records(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"Cannot load records from {path}: {error}") from error
    try:
        value = yaml.safe_load(text)
    except yaml.YAMLError:
        value = None
    if isinstance(value, list):
        return value
    try:
        records = [json.loads(line) for line in text.splitlines() if line.strip()]
    except json.JSONDecodeError as error:
        raise ValueError(f"Cannot load records from {path}: {error}") from error
    if not all(isinstance(item, dict) for item in records):
        raise ValueError(f"Records in {path} must be objects")
    return records


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict[str, Any]:
    path = SCHEMAS / f"knowledge-{name}.schema.json"
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot load schema {path}: {error}") from error
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def schema_store() -> dict[str, dict[str, Any]]:
    schemas = [json.loads(path.read_text(encoding="utf-8")) for path in SCHEMAS.glob("*.schema.json")]
    return {item["$id"]: item for item in schemas if "$id" in item}


@lru_cache(maxsize=None)
def validator_for(schema_id: str) -> Draft202012Validator:
    schemas = schema_store()
    schema = schemas[schema_id]
    resolver = RefResolver.from_schema(schema, store=schemas)
    return Draft202012Validator(
        schema,
        resolver=resolver,
        format_checker=FormatChecker(),
    )


def validate_instance(value: Any, schema: dict[str, Any], label: str, errors: list[str]) -> None:
    validator = validator_for(schema["$id"])
    for error in sorted(validator.iter_errors(value), key=lambda item: list(item.absolute_path)):
        location = ".".join(str(part) for part in error.absolute_path) or label
        errors.append(f"{label}.{location}: {error.message}")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def require_array(value: Any, label: str, errors: list[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        errors.append(f"{label} must be a JSON or YAML array")
        return []
    return [item for item in value if isinstance(item, dict)]


def validate_bundle(
    source: Any,
    chunks_value: Any,
    citations_value: Any,
    repository_references_value: Any | None = None,
) -> list[str]:
    errors: list[str] = []
    validate_instance(source, load_schema("source"), "source", errors)
    chunks = require_array(chunks_value, "chunks", errors)
    citations = require_array(citations_value, "citations", errors)
    repository_references = require_array(
        repository_references_value if repository_references_value is not None else [],
        "repositoryReferences",
        errors,
    )
    chunk_schema = load_schema("chunk")
    citation_schema = load_schema("citation")
    repository_reference_schema = load_schema("repository-reference")
    for index, chunk in enumerate(chunks):
        validate_instance(chunk, chunk_schema, f"chunks[{index}]", errors)
    for index, citation in enumerate(citations):
        validate_instance(citation, citation_schema, f"citations[{index}]", errors)
    for index, reference in enumerate(repository_references):
        validate_instance(
            reference,
            repository_reference_schema,
            f"repositoryReferences[{index}]",
            errors,
        )
    if errors or not isinstance(source, dict):
        return errors

    source_info = source["source"]
    source_hash = source["provenance"]["contentSha256"]
    source_id = source_info["id"]
    rights = source["rights"]
    source_embedding_model = source["ingestion"]["embeddingModelRef"]
    chunks_by_id: dict[str, dict[str, Any]] = {}
    ordinals: set[int] = set()
    for index, chunk in enumerate(chunks):
        chunk_id = chunk["chunkId"]
        if chunk_id in chunks_by_id:
            errors.append(f"chunks[{index}].chunkId is duplicated: {chunk_id}")
        chunks_by_id[chunk_id] = chunk
        ordinal = chunk["ordinal"]
        if ordinal in ordinals:
            errors.append(f"chunks[{index}].ordinal is duplicated: {ordinal}")
        ordinals.add(ordinal)
        if chunk["sourceId"] != source_id:
            errors.append(f"chunks[{index}].sourceId does not match source.id")
        if chunk["sourceContentSha256"] != source_hash:
            errors.append(f"chunks[{index}].sourceContentSha256 does not match source provenance")
        if sha256_text(chunk["text"]) != chunk["textSha256"]:
            errors.append(f"chunks[{index}].textSha256 does not match chunk text")
        if "embedding" in chunk and not rights["allowEmbedding"]:
            errors.append(f"chunks[{index}] contains an embedding not permitted by source rights")
        if (
            "embedding" in chunk
            and chunk["embedding"]["modelRef"] != source_embedding_model
        ):
            errors.append(
                f"chunks[{index}].embedding.modelRef does not match source ingestion model"
            )

    expected_authors = [author["displayName"] for author in source_info["authors"]]
    citation_ids: set[str] = set()
    for index, citation in enumerate(citations):
        citation_id = citation["citationId"]
        if citation_id in citation_ids:
            errors.append(f"citations[{index}].citationId is duplicated: {citation_id}")
        citation_ids.add(citation_id)
        chunk = chunks_by_id.get(citation["chunkId"])
        if chunk is None:
            errors.append(f"citations[{index}].chunkId references an unknown chunk")
            continue
        if citation["sourceId"] != source_id:
            errors.append(f"citations[{index}].sourceId does not match source.id")
        if citation["sourceContentSha256"] != source_hash:
            errors.append(f"citations[{index}].sourceContentSha256 does not match source provenance")
        if citation["chunkTextSha256"] != chunk["textSha256"]:
            errors.append(f"citations[{index}].chunkTextSha256 does not match the referenced chunk")
        if citation["locator"] != chunk["locator"]:
            errors.append(f"citations[{index}].locator does not match the referenced chunk")
        display = citation["sourceDisplay"]
        if display["authors"] != expected_authors or display["title"] != source_info["title"]:
            errors.append(f"citations[{index}].sourceDisplay does not match source metadata")
        quote = citation.get("shortQuote")
        if quote:
            if not rights["allowQuotation"]:
                errors.append(f"citations[{index}] contains a quotation not permitted by source rights")
            if quote not in chunk["text"]:
                errors.append(f"citations[{index}].shortQuote does not occur in the referenced chunk")

    reference_ids: set[str] = set()
    reference_targets: set[tuple[str, str]] = set()
    for index, reference in enumerate(repository_references):
        reference_id = reference["referenceId"]
        if reference_id in reference_ids:
            errors.append(
                f"repositoryReferences[{index}].referenceId is duplicated: {reference_id}"
            )
        reference_ids.add(reference_id)
        target = (reference["chunkId"], reference["url"].lower())
        if target in reference_targets:
            errors.append(
                f"repositoryReferences[{index}] duplicates a chunk and repository URL"
            )
        reference_targets.add(target)
        chunk = chunks_by_id.get(reference["chunkId"])
        if chunk is None:
            errors.append(
                f"repositoryReferences[{index}].chunkId references an unknown chunk"
            )
            continue
        if reference["sourceId"] != source_id:
            errors.append(
                f"repositoryReferences[{index}].sourceId does not match source.id"
            )
        if reference["locator"] != chunk["locator"]:
            errors.append(
                f"repositoryReferences[{index}].locator does not match the referenced chunk"
            )
        approval = reference["approval"]
        retrieval_policy = approval["retrievalPolicy"]
        if retrieval_policy != "none" and (
            approval["status"] != "approved" or not approval.get("reference")
        ):
            errors.append(
                f"repositoryReferences[{index}] retrieval requires explicit referenced approval"
            )
        if retrieval_policy == "clone-at-pinned-revision":
            resolved = reference.get("resolved", {})
            if not resolved.get("revision") or resolved.get("licenseStatus") != "recognized":
                errors.append(
                    f"repositoryReferences[{index}] clone requires a pinned revision and recognized license"
                )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate provenance, rights, locators, and citations in a Factory knowledge bundle"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--chunks", required=True, type=Path)
    parser.add_argument("--citations", type=Path)
    parser.add_argument("--repository-references", type=Path)
    args = parser.parse_args()
    try:
        errors = validate_bundle(
            load_document(args.source),
            load_records(args.chunks),
            load_records(args.citations) if args.citations else [],
            load_records(args.repository_references) if args.repository_references else None,
        )
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if errors:
        print("Knowledge bundle validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Knowledge bundle is valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

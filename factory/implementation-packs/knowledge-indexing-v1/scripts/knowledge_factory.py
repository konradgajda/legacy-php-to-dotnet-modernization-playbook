#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit

import yaml


PACK_ROOT = Path(__file__).resolve().parents[1]
STAGE_SCORE = {
    "discovered": 0.05,
    "extracted": 0.50,
    "needs-ocr": 0.50,
    "embedded": 0.90,
    "indexed": 1.00,
    "failed": 0.00,
}
REPOSITORY_URL = re.compile(
    r"https://(?:www\.)?(?P<host>github\.com|gitlab\.com|bitbucket\.org)/"
    r"(?P<owner>[A-Za-z0-9_.-]+)/(?P<repository>[A-Za-z0-9_.-]+(?:\.git)?)"
    r"(?:[/#?][^\s<>()\[\]{}\"']*)?",
    re.IGNORECASE,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
        os.replace(temporary_name, path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def atomic_json(path: Path, value: Any) -> None:
    atomic_text(path, json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def load_request(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ValueError(f"Cannot load request {path}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError("Knowledge indexing request must be an object")
    for section in ("request", "source", "workspace", "rights", "governance", "extraction", "embedding", "reporting"):
        if not isinstance(value.get(section), dict):
            raise ValueError(f"Missing request section: {section}")
    source = Path(value["source"].get("rootPath", "")).expanduser()
    workspace = Path(value["workspace"].get("rootPath", "")).expanduser()
    if not source.is_absolute() or not workspace.is_absolute():
        raise ValueError("source.rootPath and workspace.rootPath must be absolute")
    source = source.resolve()
    workspace = workspace.resolve()
    if not source.is_dir():
        raise ValueError(f"Source directory does not exist: {source}")
    if workspace == source or source in workspace.parents:
        raise ValueError("Private workspace must not be inside the read-only books directory")
    rights = value["rights"]
    if rights.get("status") not in {
        "owner-authorized",
        "licensed",
        "public-domain",
        "permission-granted",
        "unknown",
    }:
        raise ValueError("rights.status is not supported")
    if rights.get("status") == "unknown" and any(
        rights.get(name) is True for name in ("allowEmbedding", "allowDerivedNotes", "allowQuotation")
    ):
        raise ValueError("Unknown rights cannot authorize embeddings, notes, or quotations")
    governance = value["governance"]
    if governance.get("classification") not in {
        "public",
        "internal",
        "confidential",
        "restricted",
    }:
        raise ValueError("governance.classification is not supported")
    if governance.get("processingPolicy") != "local-only":
        raise ValueError("Knowledge Indexing v1 requires governance.processingPolicy=local-only")
    value["_requestPath"] = path.resolve().as_posix()
    value["_sourceRoot"] = source.as_posix()
    value["_workspaceRoot"] = workspace.as_posix()
    return value


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(chunk_size):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def slug(value: str, fallback: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return (normalized[:48] or fallback).rstrip("-")


def load_inventory(workspace: Path) -> dict[str, Any]:
    path = workspace / "inventory.json"
    if not path.is_file():
        return {"schemaVersion": 1, "createdAt": utc_now(), "updatedAt": utc_now(), "books": []}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("books"), list):
        raise ValueError(f"Invalid inventory: {path}")
    return value


def write_inventory(workspace: Path, inventory: dict[str, Any]) -> None:
    inventory["updatedAt"] = utc_now()
    atomic_json(workspace / "inventory.json", inventory)


def import_fitz():
    try:
        import fitz
    except ImportError as error:
        raise ValueError("PyMuPDF is required; install the pack requirements") from error
    return fitz


def pdf_metadata(path: Path) -> dict[str, Any]:
    fitz = import_fitz()
    with fitz.open(path) as document:
        metadata = document.metadata or {}
        page_count = document.page_count
        sample_indexes = sorted({0, max(0, page_count // 2), max(0, page_count - 1)})
        sample_characters = 0
        for index in sample_indexes:
            if index < page_count:
                sample_characters += len(normalize_text(document.load_page(index).get_text("text")))
        return {
            "pageCount": page_count,
            "title": (metadata.get("title") or path.stem).strip(),
            "author": (metadata.get("author") or "Unknown author").strip(),
            "subject": (metadata.get("subject") or "").strip(),
            "sampleTextCharacters": sample_characters,
        }


def discover(request: dict[str, Any]) -> dict[str, Any]:
    source = Path(request["_sourceRoot"])
    workspace = Path(request["_workspaceRoot"])
    workspace.mkdir(parents=True, exist_ok=True)
    inventory = load_inventory(workspace)
    existing = {book["relativePath"]: book for book in inventory["books"]}
    extensions = {item.lower() for item in request["source"].get("includeExtensions", [".pdf"])}
    paths = sorted(path for path in source.rglob("*") if path.is_file() and path.suffix.lower() in extensions)
    discovered: list[dict[str, Any]] = []
    for index, path in enumerate(paths, start=1):
        relative = path.relative_to(source).as_posix()
        stat = path.stat()
        previous = existing.get(relative)
        fingerprint_matches = previous and previous.get("sizeBytes") == stat.st_size and previous.get("modifiedNs") == stat.st_mtime_ns
        if fingerprint_matches:
            book = previous
        else:
            content_hash = sha256_file(path)
            metadata = pdf_metadata(path)
            source_id = f"book-{slug(metadata['title'], 'untitled')}-{content_hash[:12]}"
            book = {
                "relativePath": relative,
                "sourceId": source_id,
                "contentSha256": content_hash,
                "sizeBytes": stat.st_size,
                "modifiedNs": stat.st_mtime_ns,
                **metadata,
                "status": "discovered",
                "error": None,
                "extractedPages": 0,
                "totalChunks": 0,
                "embeddedChunks": 0,
                "lowTextPages": 0,
                "repositoryReferences": 0,
            }
        discovered.append(book)
        inventory["books"] = discovered + [existing[item.relative_to(source).as_posix()] for item in paths[index:] if item.relative_to(source).as_posix() in existing]
        write_inventory(workspace, inventory)
        write_progress(request, inventory, "discovering", current=relative)
    inventory["books"] = discovered
    write_inventory(workspace, inventory)
    for book in discovered:
        directory = workspace / "sources" / book["sourceId"]
        directory.mkdir(parents=True, exist_ok=True)
        write_source_manifest(request, book, directory)
    write_progress(request, inventory, "discovered")
    return inventory


def normalize_text(value: str) -> str:
    value = value.replace("\u00ad", "")
    value = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\s*\n\s*", " ", value)
    return value.strip()


def author_records(value: str) -> list[dict[str, str]]:
    names = [item.strip() for item in re.split(r";|\band\b|\n", value) if item.strip()]
    return [{"displayName": name} for name in names] or [{"displayName": "Unknown author"}]


def toc_paths(document: Any) -> dict[int, list[str]]:
    paths: dict[int, list[str]] = {}
    hierarchy: list[str] = []
    for item in document.get_toc(simple=True):
        if len(item) < 3:
            continue
        level, title, page_number = int(item[0]), normalize_text(str(item[1])), int(item[2])
        if page_number <= 0 or not title:
            continue
        hierarchy = hierarchy[: max(0, level - 1)]
        hierarchy.append(title)
        paths[page_number] = list(hierarchy)
    active: list[str] = []
    resolved: dict[int, list[str]] = {}
    for page_number in range(1, document.page_count + 1):
        if page_number in paths:
            active = paths[page_number]
        resolved[page_number] = list(active)
    return resolved


def page_paragraphs(page: Any) -> list[str]:
    paragraphs: list[str] = []
    for block in page.get_text("blocks", sort=True):
        if len(block) > 6 and block[6] != 0:
            continue
        text = normalize_text(str(block[4]))
        if text:
            paragraphs.append(text)
    return paragraphs


def chunk_page(
    source_id: str,
    source_hash: str,
    page_number: int,
    printed_label: str,
    printed_source: str,
    section_path: list[str],
    paragraphs: list[str],
    maximum: int,
    overlap: int,
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    start = 0
    chunk_number = 1
    while start < len(paragraphs):
        selected: list[str] = []
        end = start
        length = 0
        while end < len(paragraphs):
            candidate = paragraphs[end]
            projected = length + len(candidate) + (2 if selected else 0)
            if selected and projected > maximum:
                break
            selected.append(candidate)
            length = projected
            end += 1
        text = "\n\n".join(selected)
        chunk_id = f"{source_id}-p{page_number:06d}-c{chunk_number:04d}"
        locator = {
            "locationType": "paged",
            "pdfPageStart": page_number,
            "pdfPageEnd": page_number,
            "printedPageStart": printed_label,
            "printedPageEnd": printed_label,
            "printedPageSource": printed_source,
            "sectionPath": section_path,
            "paragraphStart": start + 1,
            "paragraphEnd": end,
        }
        if section_path:
            locator["chapter"] = section_path[0]
        chunks.append(
            {
                "schemaVersion": 1,
                "chunkId": chunk_id,
                "sourceId": source_id,
                "sourceContentSha256": source_hash,
                "ordinal": 0,
                "text": text,
                "textSha256": sha256_text(text),
                "locator": locator,
            }
        )
        if end >= len(paragraphs):
            break
        start = max(start + 1, end - overlap)
        chunk_number += 1
    return chunks


def write_source_manifest(request: dict[str, Any], book: dict[str, Any], directory: Path) -> None:
    source = {
        "schemaVersion": 1,
        "source": {
            "id": book["sourceId"],
            "type": "book",
            "title": book["title"],
            "authors": author_records(book["author"]),
            "language": "und",
        },
        "provenance": {
            "contentSha256": book["contentSha256"],
            "sourceRevision": book["contentSha256"],
            "acquiredAt": datetime.fromtimestamp(book["modifiedNs"] / 1_000_000_000, timezone.utc).isoformat(),
            "extractionMethod": "native-text",
            "provenanceReference": request["request"]["ownerApprovalReference"],
        },
        "rights": request["rights"],
        "governance": request["governance"],
        "ingestion": {
            "chunkingStrategyId": "pdf-block-paragraph-v1",
            "embeddingModelRef": request["embedding"]["modelRef"],
            "createdAt": utc_now(),
        },
    }
    atomic_text(directory / "source.yaml", yaml.safe_dump(source, sort_keys=False, allow_unicode=True))


def repository_references(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    references: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    providers = {"github.com": "github", "gitlab.com": "gitlab", "bitbucket.org": "bitbucket"}
    for chunk in chunks:
        for match in REPOSITORY_URL.finditer(chunk["text"]):
            discovered_url = match.group(0).rstrip(".,;:!?)")
            provider_host = match.group("host").lower()
            owner = match.group("owner")
            matched_repository = match.group("repository").rstrip(".,;:!?)")
            repository = matched_repository.removesuffix(".git")
            repository_path = f"{owner}/{repository}"
            canonical_url = f"https://{provider_host}/{repository_path}"
            parsed = urlsplit(discovered_url)
            repository_prefix = f"/{owner}/{matched_repository}"
            referenced_path = parsed.path[len(repository_prefix) :] if parsed.path.startswith(repository_prefix) else ""
            key = (chunk["chunkId"], canonical_url.lower())
            if key in seen:
                continue
            seen.add(key)
            digest = hashlib.sha256(
                f"{chunk['chunkId']}\n{canonical_url}".encode("utf-8")
            ).hexdigest()
            reference = {
                "schemaVersion": 1,
                "referenceId": f"repo-ref-{digest[:20]}",
                "sourceId": chunk["sourceId"],
                "chunkId": chunk["chunkId"],
                "locator": chunk["locator"],
                "url": canonical_url,
                "provider": providers[provider_host],
                "repositoryPath": repository_path,
                "discoveredAt": utc_now(),
                "approval": {"status": "pending", "retrievalPolicy": "none"},
            }
            if referenced_path:
                reference["referencedPath"] = referenced_path
            references.append(reference)
    return references


def extract(request: dict[str, Any], inventory: dict[str, Any] | None = None) -> dict[str, Any]:
    fitz = import_fitz()
    source_root = Path(request["_sourceRoot"])
    workspace = Path(request["_workspaceRoot"])
    inventory = inventory or load_inventory(workspace)
    extraction = request["extraction"]
    minimum_characters = int(extraction.get("minTextCharactersPerPage", 80))
    minimum_ratio = float(extraction.get("minimumTextPageRatio", 0.65))
    maximum = int(extraction.get("maxChunkCharacters", 3200))
    overlap = int(extraction.get("overlapParagraphs", 1))
    for book in inventory["books"]:
        if book["status"] in {"extracted", "needs-ocr", "embedded", "indexed"}:
            continue
        path = source_root / book["relativePath"]
        directory = workspace / "sources" / book["sourceId"]
        directory.mkdir(parents=True, exist_ok=True)
        try:
            chunks: list[dict[str, Any]] = []
            low_text_pages = 0
            with fitz.open(path) as document:
                sections = toc_paths(document)
                for page_index in range(document.page_count):
                    page = document.load_page(page_index)
                    paragraphs = page_paragraphs(page)
                    text_characters = sum(len(item) for item in paragraphs)
                    if text_characters < minimum_characters:
                        low_text_pages += 1
                    label = page.get_label().strip()
                    printed_source = "pdf-page-label" if label else "unresolved"
                    label = label or "UNRESOLVED"
                    chunks.extend(
                        chunk_page(
                            book["sourceId"],
                            book["contentSha256"],
                            page_index + 1,
                            label,
                            printed_source,
                            sections.get(page_index + 1, []),
                            paragraphs,
                            maximum,
                            overlap,
                        )
                    )
                    book["extractedPages"] = page_index + 1
                    book["lowTextPages"] = low_text_pages
                    write_inventory(workspace, inventory)
                    write_progress(request, inventory, "extracting", current=book["relativePath"])
            for ordinal, chunk in enumerate(chunks):
                chunk["ordinal"] = ordinal
            chunk_path = directory / "chunks.jsonl"
            atomic_text(chunk_path, "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in chunks))
            references = repository_references(chunks)
            atomic_text(
                directory / "repository-references.jsonl",
                "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in references),
            )
            write_source_manifest(request, book, directory)
            book["totalChunks"] = len(chunks)
            book["repositoryReferences"] = len(references)
            text_ratio = (book["pageCount"] - low_text_pages) / max(1, book["pageCount"])
            book["textPageRatio"] = round(text_ratio, 4)
            book["status"] = "extracted" if text_ratio >= minimum_ratio and chunks else "needs-ocr"
            book["error"] = None
        except Exception as error:
            book["status"] = "failed"
            book["error"] = f"{type(error).__name__}: {error}"
        write_inventory(workspace, inventory)
        write_progress(request, inventory, "extracting", current=book["relativePath"])
    write_progress(request, inventory, "extracted")
    return inventory


def load_chunks(path: Path) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"Invalid chunk at {path}:{line_number}")
                chunks.append(value)
    return chunks


def resolve_device(value: str) -> str:
    if value != "auto":
        return value
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def embed(request: dict[str, Any], inventory: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = Path(request["_workspaceRoot"])
    inventory = inventory or load_inventory(workspace)
    if not request["embedding"].get("enabled", True):
        write_progress(request, inventory, "embedding-disabled")
        return inventory
    if not request["rights"].get("allowEmbedding", False):
        raise ValueError("The approved rights policy does not allow embeddings")
    try:
        import numpy as np
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise ValueError("sentence-transformers and numpy are required for embedding") from error
    model_ref = request["embedding"]["modelRef"]
    model_revision = request["embedding"].get("modelRevision")
    device = resolve_device(str(request["embedding"].get("device", "auto")))
    model = SentenceTransformer(model_ref, revision=model_revision, device=device)
    batch_size = int(request["embedding"].get("batchSize", 8))
    for book in inventory["books"]:
        if book["status"] in {"embedded", "indexed", "needs-ocr", "failed"}:
            continue
        if book["status"] != "extracted":
            continue
        directory = workspace / "sources" / book["sourceId"]
        chunks = load_chunks(directory / "chunks.jsonl")
        identifiers: list[str] = []
        vectors: list[Any] = []
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            batch_vectors = model.encode(
                [item["text"] for item in batch],
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            identifiers.extend(item["chunkId"] for item in batch)
            vectors.append(batch_vectors.astype("float32"))
            book["embeddedChunks"] = len(identifiers)
            write_inventory(workspace, inventory)
            write_progress(request, inventory, "embedding", current=book["relativePath"])
        matrix = np.concatenate(vectors, axis=0) if vectors else np.empty((0, 0), dtype="float32")
        temporary = directory / ".embeddings.tmp.npz"
        np.savez_compressed(temporary, chunk_ids=np.asarray(identifiers), vectors=matrix)
        final = directory / "embeddings.npz"
        os.replace(temporary, final)
        atomic_json(
            directory / "embedding-manifest.json",
            {
                "schemaVersion": 1,
                "modelRef": model_ref,
                "modelRevision": model_revision,
                "device": device,
                "dimensions": int(matrix.shape[1]) if matrix.ndim == 2 and matrix.shape[0] else 0,
                "chunkCount": len(identifiers),
                "createdAt": utc_now(),
                "artifactSha256": sha256_file(final),
            },
        )
        book["status"] = "embedded"
        book["embeddingModelRef"] = model_ref
        book["embeddingDimensions"] = int(matrix.shape[1]) if matrix.ndim == 2 and matrix.shape[0] else 0
        write_inventory(workspace, inventory)
        write_progress(request, inventory, "embedding", current=book["relativePath"])
    write_progress(request, inventory, "embedded")
    return inventory


def progress_value(inventory: dict[str, Any]) -> float:
    books = inventory.get("books", [])
    if not books:
        return 0.0
    return round(sum(STAGE_SCORE.get(book.get("status"), 0.0) for book in books) / len(books) * 100, 2)


def progress_document(request: dict[str, Any], inventory: dict[str, Any], stage: str, current: str | None) -> dict[str, Any]:
    books = inventory.get("books", [])
    statuses: dict[str, int] = {}
    for book in books:
        statuses[book.get("status", "unknown")] = statuses.get(book.get("status", "unknown"), 0) + 1
    return {
        "schemaVersion": 1,
        "requestId": request["request"]["id"],
        "stage": stage,
        "updatedAt": utc_now(),
        "overallPercent": progress_value(inventory),
        "currentItem": current,
        "counts": {
            "totalBooks": len(books),
            "totalPages": sum(int(book.get("pageCount", 0)) for book in books),
            "extractedPages": sum(int(book.get("extractedPages", 0)) for book in books),
            "totalChunks": sum(int(book.get("totalChunks", 0)) for book in books),
            "embeddedChunks": sum(int(book.get("embeddedChunks", 0)) for book in books),
            "repositoryReferences": sum(int(book.get("repositoryReferences", 0)) for book in books),
            "statuses": statuses,
        },
        "books": [
            {
                "sourceId": book.get("sourceId"),
                "title": book.get("title"),
                "status": book.get("status"),
                "pageCount": book.get("pageCount", 0),
                "extractedPages": book.get("extractedPages", 0),
                "totalChunks": book.get("totalChunks", 0),
                "embeddedChunks": book.get("embeddedChunks", 0),
                "repositoryReferences": book.get("repositoryReferences", 0),
                "textPageRatio": book.get("textPageRatio"),
                "error": book.get("error"),
            }
            for book in books
        ],
    }


def render_markdown(progress: dict[str, Any]) -> str:
    counts = progress["counts"]
    lines = [
        "# Knowledge Indexing Progress",
        "",
        f"- Overall: **{progress['overallPercent']:.2f}%**",
        f"- Stage: `{progress['stage']}`",
        f"- Updated: `{progress['updatedAt']}`",
        f"- Books: `{counts['totalBooks']}`",
        f"- Pages extracted: `{counts['extractedPages']} / {counts['totalPages']}`",
        f"- Chunks embedded: `{counts['embeddedChunks']} / {counts['totalChunks']}`",
        f"- Repository references: `{counts['repositoryReferences']}` (pending review by default)",
        f"- Statuses: `{json.dumps(counts['statuses'], sort_keys=True)}`",
        "",
        "| Book | Status | Pages | Chunks | Embedded | Text ratio |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for book in progress["books"]:
        title = str(book.get("title") or book.get("sourceId")).replace("|", "\\|")
        ratio = "" if book.get("textPageRatio") is None else f"{book['textPageRatio']:.1%}"
        lines.append(
            f"| {title} | {book['status']} | {book['extractedPages']}/{book['pageCount']} | "
            f"{book['totalChunks']} | {book['embeddedChunks']} | {ratio} |"
        )
    return "\n".join(lines) + "\n"


def render_html(progress: dict[str, Any], refresh: int) -> str:
    rows = []
    for book in progress["books"]:
        ratio = "" if book.get("textPageRatio") is None else f"{book['textPageRatio']:.1%}"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(book.get('title') or book.get('sourceId')))}</td>"
            f"<td><span class='status'>{html.escape(str(book['status']))}</span></td>"
            f"<td>{book['extractedPages']}/{book['pageCount']}</td>"
            f"<td>{book['embeddedChunks']}/{book['totalChunks']}</td>"
            f"<td>{ratio}</td>"
            "</tr>"
        )
    percent = float(progress["overallPercent"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="{refresh}">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Knowledge Index Progress</title>
<style>
:root{{--ink:#17211b;--muted:#657168;--paper:#f3f5ef;--panel:#fff;--line:#d6ddd5;--accent:#13795b;--warn:#b45309}}
*{{box-sizing:border-box}}body{{margin:0;background:linear-gradient(135deg,#eef2e8,#f8f7f0);color:var(--ink);font:15px/1.5 Georgia,serif}}
main{{max-width:1180px;margin:0 auto;padding:32px 20px}}h1{{font:700 30px/1.1 Georgia,serif;margin:0 0 8px}}.muted{{color:var(--muted)}}
.progress{{height:18px;background:#dce3db;border:1px solid #c5cec4;margin:24px 0 8px}}.bar{{height:100%;width:{percent}%;background:var(--accent)}}
.metrics{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}}.metric{{background:var(--panel);border:1px solid var(--line);padding:14px}}.metric b{{display:block;font-size:22px}}
table{{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line)}}th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left}}th{{font-size:12px;text-transform:uppercase;color:var(--muted)}}.status{{font-family:ui-monospace,monospace}}
@media(max-width:700px){{.metrics{{grid-template-columns:1fr 1fr}}table{{font-size:12px}}th,td{{padding:7px}}}}
</style></head><body><main><h1>Knowledge Index</h1><div class="muted">Stage: {html.escape(progress['stage'])} · Updated {html.escape(progress['updatedAt'])}</div>
<div class="progress"><div class="bar"></div></div><b>{percent:.2f}% complete</b>
<div class="metrics"><div class="metric"><b>{progress['counts']['totalBooks']}</b>books</div><div class="metric"><b>{progress['counts']['extractedPages']}/{progress['counts']['totalPages']}</b>pages</div><div class="metric"><b>{progress['counts']['totalChunks']}</b>chunks</div><div class="metric"><b>{progress['counts']['embeddedChunks']}</b>embedded</div></div>
<table><thead><tr><th>Book</th><th>Status</th><th>Pages</th><th>Embeddings</th><th>Text ratio</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p class="muted">Auto-refreshes every {refresh} seconds. Private local report.</p></main></body></html>"""


def write_progress(request: dict[str, Any], inventory: dict[str, Any], stage: str, current: str | None = None) -> None:
    workspace = Path(request["_workspaceRoot"])
    progress = progress_document(request, inventory, stage, current)
    atomic_json(workspace / "progress.json", progress)
    atomic_text(workspace / "progress.md", render_markdown(progress))
    atomic_text(
        workspace / "status.html",
        render_html(progress, int(request["reporting"].get("refreshSeconds", 5))),
    )


def print_status(request: dict[str, Any]) -> None:
    workspace = Path(request["_workspaceRoot"])
    progress_path = workspace / "progress.json"
    if not progress_path.is_file():
        print("No indexing progress exists yet")
        return
    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    print(render_markdown(progress), end="")


def run(request: dict[str, Any]) -> None:
    inventory = discover(request)
    inventory = extract(request, inventory)
    inventory = embed(request, inventory)
    write_progress(request, inventory, "completed-with-blockers" if any(book["status"] in {"needs-ocr", "failed"} for book in inventory["books"]) else "embedded")


def main() -> int:
    parser = argparse.ArgumentParser(description="Local-first incremental PDF knowledge indexing")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("discover", "extract", "embed", "run", "status"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument("request", type=Path)
    args = parser.parse_args()
    try:
        request = load_request(args.request.resolve())
        if args.command == "discover":
            discover(request)
        elif args.command == "extract":
            extract(request)
        elif args.command == "embed":
            embed(request)
        elif args.command == "run":
            run(request)
        else:
            print_status(request)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

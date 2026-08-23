from __future__ import annotations

import copy
from datetime import datetime, timezone
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "factory/templates"


def load_validator():
    path = ROOT / "scripts/validate_knowledge_bundle.py"
    spec = importlib.util.spec_from_file_location("knowledge_bundle_validator", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class KnowledgeProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validator()
        cls.source = yaml.safe_load(
            (TEMPLATES / "knowledge-source.example.yaml").read_text(encoding="utf-8")
        )
        cls.chunks = yaml.safe_load(
            (TEMPLATES / "knowledge-chunks.example.json").read_text(encoding="utf-8")
        )
        cls.citations = yaml.safe_load(
            (TEMPLATES / "knowledge-citations.example.json").read_text(encoding="utf-8")
        )

    def test_synthetic_bundle_is_valid(self) -> None:
        errors = self.validator.validate_bundle(self.source, self.chunks, self.citations)

        self.assertEqual([], errors)

    def test_changed_chunk_text_is_rejected_by_hash(self) -> None:
        chunks = copy.deepcopy(self.chunks)
        chunks[0]["text"] = "Changed text"

        errors = self.validator.validate_bundle(self.source, chunks, self.citations)

        self.assertTrue(any("textSha256" in error for error in errors), errors)

    def test_citation_locator_must_match_referenced_chunk(self) -> None:
        citations = copy.deepcopy(self.citations)
        citations[0]["locator"]["printedPageStart"] = "11"

        errors = self.validator.validate_bundle(self.source, self.chunks, citations)

        self.assertTrue(any("locator" in error for error in errors), errors)

    def test_quote_must_occur_in_referenced_chunk(self) -> None:
        citations = copy.deepcopy(self.citations)
        citations[0]["shortQuote"] = "A passage that is not present."

        errors = self.validator.validate_bundle(self.source, self.chunks, citations)

        self.assertTrue(any("shortQuote" in error for error in errors), errors)

    def test_embedding_requires_source_permission(self) -> None:
        source = copy.deepcopy(self.source)
        source["rights"]["allowEmbedding"] = False

        errors = self.validator.validate_bundle(source, self.chunks, self.citations)

        self.assertTrue(any("embedding not permitted" in error for error in errors), errors)

    def test_unknown_rights_cannot_authorize_content_use(self) -> None:
        source = copy.deepcopy(self.source)
        source["rights"]["status"] = "unknown"

        errors = self.validator.validate_bundle(source, self.chunks, self.citations)

        self.assertTrue(any("allowEmbedding" in error for error in errors), errors)

    def test_chunk_embedding_model_must_match_source_ingestion(self) -> None:
        chunks = copy.deepcopy(self.chunks)
        chunks[0]["embedding"]["modelRef"] = "different-embedding-model"

        errors = self.validator.validate_bundle(self.source, chunks, self.citations)

        self.assertTrue(any("ingestion model" in error for error in errors), errors)

    def repository_reference(self) -> dict:
        chunk = self.chunks[0]
        return {
            "schemaVersion": 1,
            "referenceId": "repo-ref-0123456789abcdef0123",
            "sourceId": chunk["sourceId"],
            "chunkId": chunk["chunkId"],
            "locator": copy.deepcopy(chunk["locator"]),
            "url": "https://github.com/example/reference",
            "provider": "github",
            "repositoryPath": "example/reference",
            "discoveredAt": datetime.now(timezone.utc).isoformat(),
            "approval": {"status": "pending", "retrievalPolicy": "none"},
        }

    def test_pending_repository_reference_is_valid(self) -> None:
        errors = self.validator.validate_bundle(
            self.source,
            self.chunks,
            self.citations,
            [self.repository_reference()],
        )

        self.assertEqual([], errors)

    def test_repository_reference_must_target_known_chunk(self) -> None:
        reference = self.repository_reference()
        reference["chunkId"] = "chunk-unknown"

        errors = self.validator.validate_bundle(
            self.source,
            self.chunks,
            self.citations,
            [reference],
        )

        self.assertTrue(any("unknown chunk" in error for error in errors), errors)

    def test_repository_clone_requires_approval_revision_and_license(self) -> None:
        reference = self.repository_reference()
        reference["approval"]["retrievalPolicy"] = "clone-at-pinned-revision"

        errors = self.validator.validate_bundle(
            self.source,
            self.chunks,
            self.citations,
            [reference],
        )

        self.assertTrue(any("referenced approval" in error for error in errors), errors)
        self.assertTrue(any("recognized license" in error for error in errors), errors)

    def test_generated_jsonl_records_are_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "records.jsonl"
            path.write_text('{"id":1}\n{"id":2}\n', encoding="utf-8")

            records = self.validator.load_records(path)

        self.assertEqual([{"id": 1}, {"id": 2}], records)


if __name__ == "__main__":
    unittest.main()

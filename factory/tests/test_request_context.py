from __future__ import annotations

import copy
import importlib.util
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "factory/templates/migration-request-context.example.yaml"
VALIDATOR_PATH = ROOT / "scripts/validate_request_context.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("request_context_validator", VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RequestContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validator()
        cls.example = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))

    def validate(self, document):
        errors: list[str] = []
        warnings: list[str] = []
        self.validator.validate_schema(document, errors)
        if not errors:
            self.validator.validate_semantics(document, False, errors, warnings)
        return errors, warnings

    def test_synthetic_example_is_ready_for_bounded_overnight_work(self) -> None:
        errors, warnings = self.validate(copy.deepcopy(self.example))
        self.assertEqual([], errors)
        self.assertEqual([], warnings)

    def test_overnight_request_rejects_blocking_decision(self) -> None:
        document = copy.deepcopy(self.example)
        document["openDecisions"][0]["status"] = "blocking"
        document["openDecisions"][0]["fallback"] = ""
        errors, _ = self.validate(document)
        self.assertTrue(any("blocking decisions must be resolved" in error for error in errors))

    def test_implementation_requires_known_bad_evidence(self) -> None:
        document = copy.deepcopy(self.example)
        document["approvals"]["knownBadDetected"] = False
        document["approvals"]["knownBadEvidenceReference"] = ""
        errors, _ = self.validate(document)
        self.assertTrue(any("knownBadDetected" in error for error in errors))
        self.assertTrue(any("knownBadEvidenceReference" in error for error in errors))

    def test_cloud_supervisor_requires_approved_cloud_use(self) -> None:
        document = copy.deepcopy(self.example)
        document["approvals"]["cloudUseApproved"] = False
        errors, _ = self.validate(document)
        self.assertTrue(any("cloudUseApproved" in error for error in errors))

    def test_overnight_write_requires_worktree_isolation(self) -> None:
        document = copy.deepcopy(self.example)
        document["execution"]["isolation"] = "branch"
        errors, _ = self.validate(document)
        self.assertTrue(any("requires worktree isolation" in error for error in errors))

    def test_task_dependency_cycle_is_rejected(self) -> None:
        document = copy.deepcopy(self.example)
        document["tasks"][0]["dependsOn"] = ["verify-orders-read"]
        errors, _ = self.validate(document)
        self.assertTrue(any("dependency cycle" in error for error in errors))


if __name__ == "__main__":
    unittest.main()


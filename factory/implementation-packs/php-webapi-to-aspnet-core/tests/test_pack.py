from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PACK_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PACK_ROOT / "scripts"
PROFILE = PACK_ROOT / "profiles/aspnet-core-ef-v1.yaml"
PLATFORM_PROFILE = PACK_ROOT.parents[1] / "platform-profiles/kubernetes-helm-v1/platform-profile.yaml"


def load_script(name: str):
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"pack_{name}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ArchitectureProfileTests(unittest.TestCase):
    def test_profile_has_complete_validator_coverage(self) -> None:
        validator = load_script("validate_architecture")
        allowed, forbidden = validator.load_profile(PROFILE)
        self.assertIn("CompositionRoot", allowed)
        self.assertNotIn("Infrastructure.Persistence", allowed["Api"])
        self.assertIn("Microsoft.EntityFrameworkCore", forbidden["Api"])

    def test_validator_rejects_api_to_infrastructure_reference(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            api = root / "src/Demo.Api"
            persistence = root / "src/Demo.Infrastructure.Persistence"
            api.mkdir(parents=True)
            persistence.mkdir(parents=True)
            (persistence / "Demo.Infrastructure.Persistence.csproj").write_text(
                '<Project Sdk="Microsoft.NET.Sdk" />\n', encoding="utf-8"
            )
            (api / "Demo.Api.csproj").write_text(
                """<Project Sdk="Microsoft.NET.Sdk">
  <ItemGroup>
    <ProjectReference Include="../Demo.Infrastructure.Persistence/Demo.Infrastructure.Persistence.csproj" />
  </ItemGroup>
</Project>
""",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_architecture.py"), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn("ARCH015", result.stdout)


class FactoryControlTests(unittest.TestCase):
    def test_pack_input_requires_request_context_traceability(self) -> None:
        factory = load_script("migration_factory")
        document = json.loads(
            (PACK_ROOT / "templates/migration-input.example.json").read_text(encoding="utf-8")
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            document["legacyRepository"] = str(root / "legacy")
            document["targetRepository"] = str(root / "target")
            document["requestContext"]["path"] = str(root / "migration-request.yaml")
            document["databases"][0]["composeFile"] = str(root / "compose.yaml")
            document["linqPad"]["harnessDirectory"] = str(root / "harnesses")
            document["inputData"][0]["location"] = str(root / "fixtures.json")
            factory.validate_input(document, check_paths=False)
            del document["requestContext"]
            with self.assertRaises(factory.InputError):
                factory.validate_input(document, check_paths=False)

    def test_bootstrap_control_copy_detects_same_version_drift(self) -> None:
        factory = load_script("migration_factory")
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            factory.copy_factory_controls(target)
            self.assertTrue(
                (
                    target
                    / ".github/instructions/senior-expert-engineering.instructions.md"
                ).is_file()
            )
            (target / "AGENTS.md").write_text("local drift\n", encoding="utf-8")
            with self.assertRaises(factory.InputError):
                factory.copy_factory_controls(target)

    def test_platform_profile_records_safe_delivery_invariants(self) -> None:
        import yaml

        document = yaml.safe_load(PLATFORM_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual("platform", document["profile"]["type"])
        self.assertTrue(document["selection"]["requires_organization_approval"])
        self.assertEqual("immutable_container_image", document["artifact_contract"]["unit"])
        self.assertIn(
            "Do not treat Helm rollback as database rollback or data recovery.",
            document["rollback_and_recovery"]["rules"],
        )

    def test_selected_platform_requires_version_and_fit(self) -> None:
        validator = load_script("validate_slice")
        errors: list[str] = []
        validator.validate_platform_selection(
            {
                "decision": "selected",
                "selectedProfile": "kubernetes-helm-v1",
                "selectedProfileVersion": "",
                "profileFit": "",
                "owner": "Platform owner",
                "reason": "Approved delivery target",
                "reviewed": True,
            },
            [],
            errors,
        )
        self.assertTrue(any("selectedProfileVersion" in error for error in errors))
        self.assertTrue(any("profileFit" in error for error in errors))

    def test_factory_metrics_capture_bounded_run_usage(self) -> None:
        validator = load_script("validate_slice")
        metrics = json.loads(
            (PACK_ROOT / "templates/factory-metrics.json").read_text(encoding="utf-8")
        )
        metrics.update(
            {
                "sliceId": "orders-read",
                "requestContext": {"id": "example-run", "revision": "rev-1"},
                "profileDecision": "fit",
                "durationMinutes": {
                    "discovery": 1,
                    "design": 2,
                    "implementation": 3,
                    "parityRepair": 0,
                },
                "mismatchesFound": 0,
                "manualInterventions": 0,
                "rulesOverridden": 0,
                "validatorFalsePositives": 0,
                "escapedDefects": 0,
                "deliveryOutcome": {
                    "elapsedMinutes": 20,
                    "humanEffortMinutes": 5,
                    "reworkMinutes": 0,
                    "defectsDetectedBeforeRelease": 2,
                },
                "comparisonBaseline": {
                    "status": "comparable",
                    "method": "time-study",
                    "reason": None,
                    "reference": "baseline-study-1",
                    "comparableScope": "Same endpoint and acceptance gates",
                    "elapsedMinutes": 40,
                    "humanEffortMinutes": 15,
                    "reworkMinutes": 5,
                    "escapedDefects": 1,
                },
                "autonomousRun": {
                    "elapsedMinutes": 30,
                    "completedTasks": 2,
                    "failedTasks": 0,
                    "blockedTasks": 0,
                    "retries": 0,
                    "localWorkerInvocations": 3,
                    "cloudSupervisorInvocations": 1,
                    "cloudInputTokens": 100,
                    "cloudOutputTokens": 50,
                    "cloudCost": {"currency": "EUR", "amount": 0.25},
                    "humanReviewMinutes": 5,
                    "stopReason": "completed",
                    "firstPassAccepted": True,
                },
            }
        )
        metrics["gain"] = validator.calculated_gain(metrics)
        with tempfile.TemporaryDirectory() as temporary:
            slice_directory = Path(temporary)
            (slice_directory / "factory-metrics.json").write_text(
                json.dumps(metrics), encoding="utf-8"
            )
            (slice_directory / "design-review.json").write_text(
                json.dumps(
                    {
                        "requestContext": {
                            "id": "example-run",
                            "revision": "rev-1",
                            "maximumPhase": "review-ready",
                        }
                    }
                ),
                encoding="utf-8",
            )
            errors: list[str] = []
            validator.validate_factory_metrics(slice_directory, errors)
            self.assertEqual([], errors)

    def test_factory_metrics_reject_hand_edited_gain(self) -> None:
        validator = load_script("validate_slice")
        metrics = json.loads(
            (PACK_ROOT / "templates/factory-metrics.json").read_text(encoding="utf-8")
        )
        metrics.update(
            {
                "sliceId": "orders-read",
                "requestContext": {"id": "example-run", "revision": "rev-1"},
                "profileDecision": "fit",
                "durationMinutes": {"discovery": 1, "design": 1, "implementation": 1, "parityRepair": 0},
                "mismatchesFound": 0,
                "manualInterventions": 0,
                "rulesOverridden": 0,
                "validatorFalsePositives": 0,
                "escapedDefects": 0,
                "deliveryOutcome": {
                    "elapsedMinutes": 10,
                    "humanEffortMinutes": 4,
                    "reworkMinutes": 1,
                    "defectsDetectedBeforeRelease": 1,
                },
                "comparisonBaseline": {
                    "status": "comparable",
                    "method": "manual-comparable",
                    "reason": None,
                    "reference": "manual-run-1",
                    "comparableScope": "Same slice",
                    "elapsedMinutes": 20,
                    "humanEffortMinutes": 8,
                    "reworkMinutes": 3,
                    "escapedDefects": 1,
                },
                "gain": {
                    "calculationVersion": 1,
                    "status": "computed",
                    "reason": None,
                    "elapsedMinutesSaved": 999,
                },
                "autonomousRun": {
                    "elapsedMinutes": 10,
                    "completedTasks": 1,
                    "failedTasks": 0,
                    "blockedTasks": 0,
                    "retries": 0,
                    "localWorkerInvocations": 1,
                    "cloudSupervisorInvocations": 0,
                    "cloudInputTokens": 0,
                    "cloudOutputTokens": 0,
                    "cloudCost": {"currency": "EUR", "amount": 0},
                    "humanReviewMinutes": 4,
                    "stopReason": "completed",
                    "firstPassAccepted": True,
                },
            }
        )
        with tempfile.TemporaryDirectory() as temporary:
            slice_directory = Path(temporary)
            (slice_directory / "factory-metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
            (slice_directory / "design-review.json").write_text(
                json.dumps({"requestContext": {"id": "example-run", "revision": "rev-1"}}),
                encoding="utf-8",
            )
            errors: list[str] = []
            validator.validate_factory_metrics(slice_directory, errors)
            self.assertTrue(any("does not match measured" in error for error in errors))

    def test_mismatch_requires_reviewed_learning_record(self) -> None:
        validator = load_script("validate_slice")
        document = json.loads(
            (PACK_ROOT / "templates/learning-records.json").read_text(encoding="utf-8")
        )
        document.update(
            {
                "sliceId": "orders-read",
                "closure": {
                    "reviewed": True,
                    "reviewer": "Migration reviewer",
                    "reviewedAt": "2026-08-23T12:00:00Z",
                    "noConfirmedLessonsReason": "No confirmed reusable or local lesson",
                },
            }
        )
        with tempfile.TemporaryDirectory() as temporary:
            slice_directory = Path(temporary)
            (slice_directory / "learning-records.json").write_text(
                json.dumps(document), encoding="utf-8"
            )
            errors: list[str] = []
            validator.validate_learning_records(
                slice_directory,
                {"sliceId": "orders-read", "mismatchesFound": 1},
                errors,
            )
            self.assertTrue(any("mismatchesFound requires" in error for error in errors))

    def test_learning_report_calculates_gain_from_raw_measurements(self) -> None:
        report = load_script("learning_report")
        gain = report.calculate_gain(
            {
                "escapedDefects": 1,
                "deliveryOutcome": {
                    "elapsedMinutes": 60,
                    "humanEffortMinutes": 20,
                    "reworkMinutes": 5,
                },
                "comparisonBaseline": {
                    "status": "comparable",
                    "elapsedMinutes": 100,
                    "humanEffortMinutes": 50,
                    "reworkMinutes": 15,
                    "escapedDefects": 3,
                },
            }
        )
        self.assertEqual(40, gain["elapsedMinutesSaved"])
        self.assertEqual(40.0, gain["elapsedGainPercent"])
        self.assertEqual(30, gain["humanEffortMinutesSaved"])
        self.assertEqual(60.0, gain["humanEffortGainPercent"])
        self.assertEqual(2, gain["escapedDefectsReduction"])


class EvidenceReceiptTests(unittest.TestCase):
    def test_recorder_captures_successful_command_and_hashes_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            slice_directory = target / "migration/slices/sample"
            slice_directory.mkdir(parents=True)
            (slice_directory / "design-review.json").write_text(
                json.dumps(
                    {
                        "architecture": {
                            "selectedProfile": "aspnet-core-ef-v1",
                            "selectedProfileVersion": "1.2.0",
                        }
                    }
                ),
                encoding="utf-8",
            )
            profiles = target / "profiles"
            profiles.mkdir()
            (profiles / PROFILE.name).write_bytes(PROFILE.read_bytes())
            pack_record = target / ".migration-factory/pack.json"
            pack_record.parent.mkdir()
            pack_record.write_bytes((PACK_ROOT / "pack.json").read_bytes())

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "record_evidence.py"),
                    str(slice_directory),
                    "--name",
                    "architecture",
                    "--",
                    sys.executable,
                    "-c",
                    "print('receipt-ok')",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            receipt = json.loads(
                (slice_directory / "evidence/receipts/architecture.json").read_text(encoding="utf-8")
            )
            log = (slice_directory / receipt["output"]["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(log).hexdigest(), receipt["output"]["sha256"])
            validator = load_script("validate_slice")
            self.assertEqual(validator.canonical_receipt_hash(receipt), receipt["receiptSha256"])


if __name__ == "__main__":
    unittest.main()

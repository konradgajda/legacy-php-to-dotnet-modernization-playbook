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
    def test_bootstrap_control_copy_detects_same_version_drift(self) -> None:
        factory = load_script("migration_factory")
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            factory.copy_factory_controls(target)
            (target / "AGENTS.md").write_text("local drift\n", encoding="utf-8")
            with self.assertRaises(factory.InputError):
                factory.copy_factory_controls(target)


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
                            "selectedProfileVersion": "1.1.0",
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

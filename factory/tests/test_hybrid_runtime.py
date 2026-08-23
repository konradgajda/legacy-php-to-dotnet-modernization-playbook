from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "factory/runtime-profiles/hybrid-wsl-v1"
EXAMPLE = ROOT / "factory/templates/migration-request-context.example.yaml"


def load_module(name: str, path: Path):
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ControllerTests(unittest.TestCase):
    def test_admission_routes_bounded_tasks_and_records_usage(self) -> None:
        controller = load_module(
            "hybrid_factory_controller", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            runs = root / "runs"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            store = controller.RunStore(intake, runs)

            state = store.admit("request.yaml")
            self.assertEqual("admitted", state["status"])
            self.assertNotIn(str(intake), json.dumps(state))

            first = controller.next_task(state)
            self.assertEqual("implement-orders-read", first["id"])
            self.assertEqual("local-worker", first["route"])
            controller.record_result(
                state,
                first["id"],
                {"outcome": "succeeded", "evidenceRefs": ["evidence/build.json"]},
            )

            second = controller.next_task(state)
            self.assertEqual("verify-orders-read", second["id"])
            self.assertEqual("cloud-supervisor", second["route"])
            controller.record_result(
                state,
                second["id"],
                {
                    "outcome": "succeeded",
                    "evidenceRefs": ["evidence/review.json"],
                    "cloudInputTokens": 100,
                    "cloudOutputTokens": 25,
                    "cloudAmount": 0.1,
                },
            )
            self.assertIsNone(controller.next_task(state))
            self.assertEqual("completed", state["status"])
            self.assertEqual(1, state["usage"]["localInvocations"])
            self.assertEqual(1, state["usage"]["cloudInvocations"])

    def test_admission_rejects_intake_path_traversal(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_traversal",
            RUNTIME / "controller/factory_controller.py",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            outside = root / "request.yaml"
            outside.write_bytes(EXAMPLE.read_bytes())
            store = controller.RunStore(intake, root / "runs")
            with self.assertRaises(controller.ControllerError):
                store.admit("../request.yaml")


class WorkerTests(unittest.TestCase):
    def test_worker_executes_only_the_named_request_gate(self) -> None:
        document = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            legacy = root / "legacy"
            target = root / "target"
            harness = root / "harness"
            evidence = root / "evidence"
            intake = root / "input"
            for directory in (legacy, target, harness, evidence, intake):
                directory.mkdir()
            implementation_input = intake / "migration-input.json"
            implementation_input.write_text("{}\n", encoding="utf-8")
            subprocess.run(["git", "init", str(target)], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(target), "config", "user.email", "synthetic@example.invalid"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(target), "config", "user.name", "Synthetic Test"], check=True
            )
            (target / "README.md").write_text("synthetic\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(target), "add", "README.md"], check=True)
            subprocess.run(
                ["git", "-C", str(target), "commit", "-m", "synthetic baseline"],
                check=True,
                capture_output=True,
            )
            worktree = root / "worktrees" / "run"
            worktree.parent.mkdir()
            subprocess.run(
                ["git", "-C", str(target), "worktree", "add", "--detach", str(worktree)],
                check=True,
                capture_output=True,
            )

            workspace_paths = {
                "legacy-source": legacy,
                "target-source": target,
                "parity-harness": harness,
            }
            for workspace in document["workspaces"]:
                workspace["rootPath"] = str(workspace_paths[workspace["id"]])
                if workspace["id"] == "target-source":
                    workspace["startingRevision"] = subprocess.run(
                        ["git", "-C", str(target), "rev-parse", "HEAD"],
                        capture_output=True,
                        text=True,
                        check=True,
                    ).stdout.strip()
            document["request"]["implementationPack"]["inputFile"] = str(implementation_input)
            document["execution"]["allowedCommandPrefixes"] = [sys.executable]
            document["execution"]["allowedWritePaths"] = [str(worktree.parent), str(evidence)]
            document["outputs"]["rootPath"] = str(evidence)
            document["qualityGates"] = [
                {
                    "id": gate_id,
                    "required": True,
                    "execution": "local-command",
                    "command": [sys.executable, "-c", "print('WORKER_GATE_OK')"],
                    "acceptanceCriteria": ["The synthetic gate exits successfully."],
                }
                for gate_id in (
                    "build",
                    "architecture",
                    "contract",
                    "integration",
                    "differential",
                    "security",
                )
            ]
            request = intake / "request.yaml"
            request.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            receipts = evidence / "worker-receipts"

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNTIME / "worker/factory_worker.py"),
                    str(request),
                    "build",
                    "--playbook-root",
                    str(ROOT),
                    "--worktree",
                    str(worktree),
                    "--receipt-directory",
                    str(receipts),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("WORKER_GATE_OK", result.stdout)
            receipt = json.loads((receipts / "build.json").read_text(encoding="utf-8"))
            self.assertEqual("build", receipt["gateId"])
            self.assertEqual(0, receipt["exitCode"])


if __name__ == "__main__":
    unittest.main()

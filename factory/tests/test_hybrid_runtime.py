from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from pathlib import Path
from urllib.request import Request, urlopen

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
            self.assertEqual("discover-orders-contract-data", first["id"])
            self.assertEqual("local-worker", first["route"])
            controller.record_result(
                state,
                first["id"],
                {"outcome": "succeeded", "evidenceRefs": ["evidence/build.json"]},
            )

            dispatched = []
            for expected_id in (
                "characterize-orders-read",
                "implement-orders-read",
                "verify-orders-read",
                "review-orders-controller",
            ):
                task = controller.next_task(state)
                dispatched.append(task)
                self.assertEqual(expected_id, task["id"])
                is_cloud = task["route"] == "cloud-supervisor"
                controller.record_result(
                    state,
                    task["id"],
                    {
                        "outcome": "succeeded",
                        "evidenceRefs": [f"evidence/{task['id']}.json"],
                        "cloudInputTokens": 100 if is_cloud else 0,
                        "cloudOutputTokens": 25 if is_cloud else 0,
                        "cloudAmount": 0.1 if is_cloud else 0,
                    },
                )
            self.assertEqual("cloud-supervisor", dispatched[-2]["route"])
            self.assertEqual("cloud-supervisor", dispatched[-1]["route"])
            self.assertIsNone(controller.next_task(state))
            self.assertEqual("completed", state["status"])
            self.assertEqual(3, state["usage"]["localInvocations"])
            self.assertEqual(2, state["usage"]["cloudInvocations"])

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

    def test_sqlite_is_authoritative_and_exports_reports(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_sqlite", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            store = controller.RunStore(intake, root / "runs")

            state = store.admit("request.yaml")
            run_directory = store.run_directory(state["runId"])
            (run_directory / "state.json").write_text("not authoritative\n", encoding="utf-8")

            loaded = store.load(state["runId"])
            self.assertEqual(state["runId"], loaded["runId"])
            self.assertTrue((run_directory / "morning-report.json").is_file())
            self.assertIn(
                "Factory morning report",
                (run_directory / "morning-report.md").read_text(encoding="utf-8"),
            )

    def test_expired_lease_is_recovered_and_stale_result_is_rejected(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_lease", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            state = controller.RunStore(intake, root / "runs").admit("request.yaml")
            started = datetime(2030, 1, 1, tzinfo=timezone.utc)

            first = controller.next_task(state, worker_id="worker-a", now=started)
            stale_attempt = first["attemptId"]
            recovered = controller.recover_expired_tasks(
                state, started + timedelta(seconds=controller.DEFAULT_LEASE_SECONDS + 1)
            )
            self.assertEqual("pending", first["status"])
            self.assertEqual("pending", recovered[0]["status"])

            second = controller.next_task(
                state,
                worker_id="worker-b",
                now=started + timedelta(seconds=controller.DEFAULT_LEASE_SECONDS + 2),
            )
            self.assertNotEqual(stale_attempt, second["attemptId"])
            with self.assertRaises(controller.ControllerError):
                controller.record_result(
                    state,
                    second["id"],
                    {"attemptId": stale_attempt, "outcome": "succeeded"},
                )

    def test_heartbeat_extends_matching_lease(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_heartbeat", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            state = controller.RunStore(intake, root / "runs").admit("request.yaml")
            started = datetime(2030, 1, 1, tzinfo=timezone.utc)
            task = controller.next_task(state, worker_id="worker-a", now=started)

            controller.heartbeat_task(
                state,
                task["id"],
                {"attemptId": task["attemptId"], "workerId": "worker-a", "leaseSeconds": 600},
                now=started + timedelta(seconds=60),
            )

            self.assertEqual(
                started + timedelta(seconds=660), controller.parse_time(task["leaseExpiresAt"])
            )

    def test_cloud_budget_is_reserved_before_dispatch_and_settled(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_budget", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            request = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
            request["tasks"] = [request["tasks"][1]]
            request["tasks"][0]["dependsOn"] = []
            request["execution"]["cloudBudget"]["maxAmount"] = 1.0
            (intake / "request.yaml").write_text(
                yaml.safe_dump(request, sort_keys=False), encoding="utf-8"
            )
            state = controller.RunStore(intake, root / "runs").admit("request.yaml")

            self.assertIsNone(
                controller.next_task(state, worker_id="worker-a", estimated_cloud_amount=1.01)
            )
            self.assertEqual("cloud-budget-reservation-denied", state["stopReason"])

            state["status"] = "admitted"
            state["stopReason"] = None
            task = controller.next_task(
                state, worker_id="worker-a", estimated_cloud_amount=0.75
            )
            self.assertEqual(0.75, state["usage"]["reservedCloudAmount"])
            controller.record_result(
                state,
                task["id"],
                {"attemptId": task["attemptId"], "outcome": "succeeded", "cloudAmount": 0.5},
            )
            self.assertEqual(0.0, state["usage"]["reservedCloudAmount"])
            self.assertEqual(0.5, state["usage"]["cloudAmount"])

    def test_idempotency_response_is_persisted_with_state_event(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_idempotency", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            store = controller.RunStore(intake, root / "runs")
            state = store.admit("request.yaml")
            response = {"run": state, "task": None}
            store.save(
                state,
                "dispatch-empty",
                {"taskId": None},
                ("synthetic-scope", "synthetic-key", HTTPStatus.OK, response),
            )

            status, replay = store.idempotent_result("synthetic-scope", "synthetic-key")
            self.assertEqual(HTTPStatus.OK, status)
            self.assertEqual(state["runId"], replay["run"]["runId"])

    def test_http_dispatch_replays_an_idempotent_response(self) -> None:
        controller = load_module(
            "hybrid_factory_controller_http", RUNTIME / "controller/factory_controller.py"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(EXAMPLE.read_bytes())
            store = controller.RunStore(intake, root / "runs")
            state = store.admit("request.yaml")
            server = controller.ThreadingHTTPServer(("127.0.0.1", 0), controller.Handler)
            server.store = store
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            previous_token = os.environ.get("FACTORY_CONTROL_TOKEN")
            os.environ["FACTORY_CONTROL_TOKEN"] = "synthetic-token"
            thread.start()
            try:
                url = (
                    f"http://127.0.0.1:{server.server_port}/v1/runs/{state['runId']}/next"
                )
                body = json.dumps(
                    {"workerId": "worker-a", "leaseSeconds": 300, "estimatedCloudAmount": 0}
                ).encode("utf-8")
                headers = {
                    "Authorization": "Bearer synthetic-token",
                    "Content-Type": "application/json",
                    "Idempotency-Key": "dispatch-1",
                }
                first = json.loads(
                    urlopen(Request(url, data=body, headers=headers, method="POST")).read()
                )
                second = json.loads(
                    urlopen(Request(url, data=body, headers=headers, method="POST")).read()
                )
                loaded = store.load(state["runId"])

                self.assertEqual(first["task"]["attemptId"], second["task"]["attemptId"])
                self.assertEqual(1, loaded["usage"]["localInvocations"])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)
                if previous_token is None:
                    os.environ.pop("FACTORY_CONTROL_TOKEN", None)
                else:
                    os.environ["FACTORY_CONTROL_TOKEN"] = previous_token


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

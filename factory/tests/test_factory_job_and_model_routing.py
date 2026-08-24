from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
WEBSITE_EXAMPLE = ROOT / "factory/templates/factory-job-request.website.example.yaml"
CATALOG_EXAMPLE = ROOT / "factory/runtime-profiles/hybrid-wsl-v1/model-catalog.example.yaml"
PORTABLE_CATALOG_EXAMPLE = ROOT / "factory/runtime-profiles/portable-cloud-v1/model-catalog.example.yaml"


def load_module(name: str, path: Path):
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FactoryJobTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_module(
            "factory_job_validator", ROOT / "scripts/validate_factory_job.py"
        )

    def test_synthetic_website_job_is_ready_for_bounded_overnight_work(self) -> None:
        errors, warnings = self.validator.validate_factory_job(WEBSITE_EXAMPLE)

        self.assertEqual([], errors)
        self.assertEqual([], warnings)

    def test_overnight_job_requires_a_known_bad_gate_result(self) -> None:
        request = yaml.safe_load(WEBSITE_EXAMPLE.read_text(encoding="utf-8"))
        request["approvals"]["gateHarnessKnownBadDetected"] = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.yaml"
            path.write_text(yaml.safe_dump(request, sort_keys=False), encoding="utf-8")

            errors, _ = self.validator.validate_factory_job(path)

        self.assertTrue(
            any("gateHarnessKnownBadDetected" in error for error in errors), errors
        )

    def test_controller_admits_a_generic_website_job(self) -> None:
        controller = load_module(
            "generic_job_controller",
            ROOT / "factory/runtime-profiles/hybrid-wsl-v1/controller/factory_controller.py",
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            intake = root / "intake"
            intake.mkdir()
            (intake / "request.yaml").write_bytes(WEBSITE_EXAMPLE.read_bytes())

            state = controller.RunStore(intake, root / "runs").admit("request.yaml")

            task = controller.next_task(state)
            controller.record_result(
                state,
                task["id"],
                {
                    "outcome": "succeeded",
                    "modelUsage": {
                        "modelRef": "codex-fast-model",
                        "provider": "openai",
                        "adapter": "cloud-agent",
                        "catalogId": "private-catalog",
                        "catalogObservedAt": "2030-01-05T08:00:00Z",
                        "promotionRef": None,
                        "inputTokens": 100,
                        "outputTokens": 20,
                        "billedAmount": 0.05,
                    },
                },
            )

        self.assertEqual("greenfield-website", state["request"]["jobType"])
        self.assertEqual("codex-fast-model", state["tasks"][0]["modelRequest"]["preferredModelRef"])
        self.assertEqual("codex-code-model", state["tasks"][1]["modelRequest"]["preferredModelRef"])
        self.assertEqual("model-router", state["tasks"][0]["route"])
        self.assertEqual("medium", state["tasks"][1]["modelRequest"]["reasoningEffort"])
        self.assertEqual(1, state["usage"]["byModel"]["codex-fast-model"]["invocations"])

    def test_worker_executes_a_named_gate_for_a_generic_job(self) -> None:
        document = yaml.safe_load(WEBSITE_EXAMPLE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "source"
            template = root / "template"
            target = root / "target"
            evidence = root / "evidence"
            intake = root / "intake"
            for path in (source, template, target, evidence, intake):
                path.mkdir()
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
            revision = subprocess.run(
                ["git", "-C", str(target), "rev-parse", "HEAD"],
                text=True,
                capture_output=True,
                check=True,
            ).stdout.strip()
            worktree = root / "worktrees" / "run"
            worktree.parent.mkdir()
            subprocess.run(
                ["git", "-C", str(target), "worktree", "add", "--detach", str(worktree)],
                check=True,
                capture_output=True,
            )

            paths = {"source-materials": source, "site-template": template, "target-site": target}
            for workspace in document["workspaces"]:
                workspace["transport"] = "local"
                workspace.pop("hostAlias", None)
                workspace["rootPath"] = str(paths[workspace["id"]])
                if workspace["id"] == "target-site":
                    workspace["startingRevision"] = revision
            document["execution"]["allowedCommandPrefixes"] = [sys.executable]
            document["execution"]["allowedWritePaths"] = [str(worktree.parent), str(evidence)]
            document["outputs"]["rootPath"] = str(evidence)
            document["qualityGates"] = [
                {
                    "id": "build",
                    "required": True,
                    "execution": "local-command",
                    "command": [sys.executable, "-c", "print('GENERIC_GATE_OK')"],
                    "acceptanceCriteria": ["The synthetic gate succeeds."],
                }
            ]
            request = intake / "factory-job.yaml"
            request.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            (intake / "model-catalog.yaml").write_bytes(CATALOG_EXAMPLE.read_bytes())
            receipts = evidence / "receipts"

            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "factory/runtime-profiles/hybrid-wsl-v1/worker/factory_worker.py"),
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
            receipt = json.loads((receipts / "build.json").read_text(encoding="utf-8"))

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("GENERIC_GATE_OK", result.stdout)
        self.assertEqual("build", receipt["gateId"])

    def test_worker_executes_a_github_publish_gate_for_a_generic_job(self) -> None:
        document = yaml.safe_load(WEBSITE_EXAMPLE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "source"
            template = root / "template"
            target = root / "target"
            evidence = root / "evidence"
            intake = root / "intake"
            remote = root / "remote.git"
            for path in (source, template, target, evidence, intake):
                path.mkdir()
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(target)], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(target), "config", "user.email", "synthetic@example.invalid"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(target), "config", "user.name", "Synthetic Test"], check=True
            )
            subprocess.run(["git", "-C", str(target), "remote", "add", "origin", str(remote)], check=True)
            (target / "README.md").write_text("synthetic\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(target), "add", "README.md"], check=True)
            subprocess.run(
                ["git", "-C", str(target), "commit", "-m", "synthetic baseline"],
                check=True,
                capture_output=True,
            )
            revision = subprocess.run(
                ["git", "-C", str(target), "rev-parse", "HEAD"],
                text=True,
                capture_output=True,
                check=True,
            ).stdout.strip()
            worktree = root / "worktrees" / "run"
            worktree.parent.mkdir()
            subprocess.run(
                ["git", "-C", str(target), "worktree", "add", "--detach", str(worktree)],
                check=True,
                capture_output=True,
            )

            paths = {"source-materials": source, "site-template": template, "target-site": target}
            for workspace in document["workspaces"]:
                workspace["transport"] = "local"
                workspace.pop("hostAlias", None)
                workspace["rootPath"] = str(paths[workspace["id"]])
                if workspace["id"] == "target-site":
                    workspace["startingRevision"] = revision
            document["execution"]["allowedWritePaths"] = [str(worktree.parent), str(evidence)]
            document["outputs"]["rootPath"] = str(evidence)
            document["qualityGates"] = [
                {
                    "id": "publish-draft",
                    "required": True,
                    "execution": "github-publish",
                    "github": {
                        "remote": "origin",
                        "branch": "factory/synthetic-publish",
                        "commitMessage": "factory: synthetic publish",
                        "createPullRequest": False,
                    },
                    "acceptanceCriteria": ["The synthetic publish branch is pushed."],
                }
            ]

            (worktree / "CHANGELOG.md").write_text("synthetic publish\n", encoding="utf-8")
            request = intake / "factory-job.yaml"
            request.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            (intake / "model-catalog.yaml").write_bytes(CATALOG_EXAMPLE.read_bytes())
            receipts = evidence / "receipts"

            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "factory/runtime-profiles/hybrid-wsl-v1/worker/factory_worker.py"),
                    str(request),
                    "publish-draft",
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
            receipt = json.loads((receipts / "publish-draft.json").read_text(encoding="utf-8"))
            pushed_ref = subprocess.run(
                ["git", "--git-dir", str(remote), "show-ref", "--verify", "refs/heads/factory/synthetic-publish"],
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertIn("GITHUB_PUBLISH_OK", result.stdout)
        self.assertEqual("publish-draft", receipt["gateId"])
        self.assertTrue(receipt["githubPublish"]["pushed"])
        self.assertEqual(0, pushed_ref.returncode, pushed_ref.stdout + pushed_ref.stderr)


class ModelRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.router = load_module(
            "factory_model_router",
            ROOT / "factory/runtime-profiles/hybrid-wsl-v1/controller/model_router.py",
        )
        cls.catalog = cls.router.load_catalog(CATALOG_EXAMPLE)

    def policy(self, mode: str = "cost-optimized") -> dict:
        return {
            "mode": mode,
            "preferredModelRef": "codex-code-model",
            "allowedFallbackModelRefs": ["codex-fast-model"],
            "catalogMaxAgeHours": 72,
            "promotionHandling": "verified-active-only",
            "pricingFallback": "stop",
            "maxCostWeightPerInvocation": 6,
            "preferredModelCondition": {
                "promotionRef": "synthetic-weekend-code-discount",
                "onInactive": "reoptimize",
            },
        }

    def test_verified_promotion_can_change_cost_optimized_selection(self) -> None:
        during_promotion = self.router.select_model(
            self.catalog,
            self.policy(),
            "implementer",
            {"code-generation"},
            datetime(2030, 1, 5, 12, tzinfo=timezone.utc),
        )
        after_promotion = self.router.select_model(
            self.catalog,
            self.policy(),
            "implementer",
            {"code-generation"},
            datetime(2030, 1, 7, 6, tzinfo=timezone.utc),
        )

        self.assertEqual("codex-code-model", during_promotion["modelRef"])
        self.assertEqual("synthetic-weekend-code-discount", during_promotion["promotionRef"])
        self.assertEqual(1.0, during_promotion["effectiveCostWeight"])
        self.assertEqual("codex-fast-model", after_promotion["modelRef"])

    def test_pinned_mode_honors_the_owner_preference(self) -> None:
        policy = self.policy("pinned")
        policy.pop("preferredModelCondition")
        selected = self.router.select_model(
            self.catalog,
            policy,
            "implementer",
            {"code-generation"},
            datetime(2030, 1, 7, 6, tzinfo=timezone.utc),
        )

        self.assertEqual("codex-code-model", selected["modelRef"])

    def test_reasoning_effort_filters_models_and_is_recorded(self) -> None:
        policy = self.policy("quality-first")
        policy.pop("preferredModelCondition")
        policy["allowedFallbackModelRefs"] = [
            "codex-fast-model",
            "codex-code-model",
            "codex-reasoning-model",
        ]
        policy["reasoningEffort"] = "high"

        selected = self.router.select_model(
            self.catalog,
            policy,
            "implementer",
            {"code-generation", "code-editing"},
            datetime(2030, 1, 7, 6, tzinfo=timezone.utc),
        )

        self.assertEqual("codex-reasoning-model", selected["modelRef"])
        self.assertEqual("high", selected["reasoningEffort"])

    def test_local_model_is_not_eligible_for_implementation(self) -> None:
        policy = self.policy("cost-optimized")
        policy.pop("preferredModelCondition")
        policy["preferredModelRef"] = "local-qwen-coder"
        policy["allowedFallbackModelRefs"] = ["local-qwen-coder"]

        with self.assertRaisesRegex(self.router.ModelRoutingError, "No allowed model"):
            self.router.select_model(
                self.catalog,
                policy,
                "implementer",
                {"code-generation"},
                datetime(2030, 1, 7, 6, tzinfo=timezone.utc),
            )

    def test_expired_required_promotion_can_stop_selection(self) -> None:
        policy = self.policy("preferred-first")
        policy["preferredModelCondition"]["onInactive"] = "stop"

        with self.assertRaisesRegex(self.router.ModelRoutingError, "promotion is not active"):
            self.router.select_model(
                self.catalog,
                policy,
                "implementer",
                {"code-generation"},
                datetime(2030, 1, 7, 6, tzinfo=timezone.utc),
            )

    def test_stale_catalog_stops_unattended_routing(self) -> None:
        with self.assertRaisesRegex(self.router.ModelRoutingError, "stale"):
            self.router.select_model(
                self.catalog,
                self.policy(),
                "implementer",
                {"code-generation"},
                datetime(2030, 1, 9, 12, tzinfo=timezone.utc),
            )

    def test_portable_catalog_contains_only_cloud_agents(self) -> None:
        catalog = self.router.load_catalog(PORTABLE_CATALOG_EXAMPLE)

        self.assertTrue(catalog["models"])
        self.assertTrue(all(model["adapter"] == "cloud-agent" for model in catalog["models"]))


class CodexAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.agent = load_module(
            "factory_codex_agent",
            ROOT / "factory/runtime-profiles/hybrid-wsl-v1/worker/codex_agent.py",
        )

    def test_command_uses_stdin_workspace_sandbox_and_selected_reasoning(self) -> None:
        command = self.agent.build_command(
            "/usr/bin/codex",
            {"model": "synthetic-model", "reasoningEffort": "high"},
            Path("/private/worktree"),
            True,
        )

        self.assertEqual("-", command[-1])
        self.assertIn("workspace-write", command)
        self.assertIn("synthetic-model", command)
        self.assertIn('model_reasoning_effort="high"', command)
        self.assertNotIn("CODEX_API_KEY", " ".join(command))

    def test_jsonl_parser_extracts_usage_and_final_message(self) -> None:
        output = b"\n".join(
            [
                b'{"type":"thread.started","thread_id":"synthetic"}',
                b'{"type":"item.completed","item":{"type":"agent_message","text":"done"}}',
                b'{"type":"turn.completed","usage":{"input_tokens":10,"cached_input_tokens":4,"output_tokens":3,"reasoning_output_tokens":2}}',
            ]
        )

        events, usage, final_message = self.agent.parse_events(output)

        self.assertEqual(3, len(events))
        self.assertEqual(10, usage["inputTokens"])
        self.assertEqual(2, usage["reasoningOutputTokens"])
        self.assertEqual("done", final_message)

    def test_file_scope_rejects_agent_changes_outside_declared_directories(self) -> None:
        violations = self.agent.outside_file_scope(
            ["src/Orders.cs", "tests/OrdersTests.cs", "secrets.env"],
            ["src", "tests/*.cs"],
        )

        self.assertEqual(["secrets.env"], violations)


if __name__ == "__main__":
    unittest.main()

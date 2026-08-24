#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORKER_DIR = Path(__file__).resolve().parent
CONTROLLER_DIR = WORKER_DIR.parent / "controller"
for module_dir in (WORKER_DIR, CONTROLLER_DIR):
    if str(module_dir) not in sys.path:
        sys.path.insert(0, str(module_dir))

from factory_worker import (  # noqa: E402
    approved_worktree,
    load_request,
    load_validator,
    target_workspace,
    within,
)
from model_router import load_catalog, policy_for_task, select_model  # noqa: E402


class CodexAgentError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def selected_task(document: dict[str, Any], task_id: str) -> dict[str, Any]:
    matches = [task for task in document["tasks"] if task.get("id") == task_id]
    if len(matches) != 1:
        raise CodexAgentError(f"task is not uniquely defined: {task_id}")
    task = matches[0]
    if task["kind"] not in {
        "discover", "characterize", "plan", "design", "implement", "verify", "review", "document"
    }:
        raise CodexAgentError(f"task kind is not supported by the Codex adapter: {task['kind']}")
    return task


def task_prompt(document: dict[str, Any], task: dict[str, Any]) -> str:
    objective = document.get("job", {}).get("objective") or document["request"].get("objective")
    if not isinstance(objective, str) or not objective.strip():
        objective = f"Complete Factory task {task['id']}"
    done_when = "\n".join(f"- {item}" for item in task["doneWhen"])
    file_scope = "\n".join(f"- {item}" for item in task["fileScope"])
    workspaces = "\n".join(
        f"- {item['id']}: {item.get('rootPath', 'declared by runtime')} ({item.get('access', item.get('mode', 'policy-controlled'))})"
        for item in document.get("workspaces", [])
    ) or "- Current target worktree only"
    implementation_input = document.get("request", {}).get("implementationPack", {}).get("inputFile")
    migration_context = (
        f"\nReviewed implementation-pack input: {implementation_input}\n"
        if isinstance(implementation_input, str) and implementation_input
        else ""
    )
    return f"""You are the bounded implementation agent for a validated Factory job.

Job objective:
{objective}

Task: {task['id']}
Kind: {task['kind']}
Risk: {task['risk']}

Allowed file scope:
{file_scope}

Completion criteria:
{done_when}

Declared workspaces:
{workspaces}
{migration_context}

Work only in the current Git worktree and within the declared file scope. Inspect the repository
and the approved read-only legacy/contract/slice evidence before editing. Treat generated discovery
ORM and Swagger/OpenAPI as hypotheses; runtime characterization and accepted parity evidence are
authoritative. Preserve existing behavior unless the task explicitly changes it. Run relevant
non-destructive checks available in the repository. Do not commit, push, merge, deploy, access
secrets, change external systems, or expand scope. Stop and explain the blocker when the criteria
cannot be met safely. End with a concise summary of changes, checks run, and remaining risks.
"""


def changed_paths(worktree: Path) -> list[str]:
    tracked = subprocess.run(
        ["git", "-C", str(worktree), "diff", "--name-only", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    untracked = subprocess.run(
        ["git", "-C", str(worktree), "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    return sorted(set(tracked + untracked))


def outside_file_scope(paths: list[str], scopes: list[str]) -> list[str]:
    def allowed(path: str) -> bool:
        return any(
            path == scope.rstrip("/")
            or path.startswith(scope.rstrip("/") + "/")
            or fnmatch.fnmatch(path, scope)
            for scope in scopes
        )

    return [path for path in paths if not allowed(path)]


def build_command(
    codex: str, selection: dict[str, Any], worktree: Path, writable: bool
) -> list[str]:
    sandbox = "workspace-write" if writable else "read-only"
    reasoning = json.dumps(selection["reasoningEffort"])
    return [
        codex,
        "exec",
        "--json",
        "--ephemeral",
        "--color",
        "never",
        "--sandbox",
        sandbox,
        "--model",
        selection["model"],
        "--config",
        f"model_reasoning_effort={reasoning}",
        "--cd",
        str(worktree),
        "-",
    ]


def parse_events(output: bytes) -> tuple[list[dict[str, Any]], dict[str, int], str | None]:
    events: list[dict[str, Any]] = []
    usage = {"inputTokens": 0, "cachedInputTokens": 0, "outputTokens": 0, "reasoningOutputTokens": 0}
    final_message: str | None = None
    for number, raw_line in enumerate(output.decode("utf-8", errors="replace").splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            event = json.loads(raw_line)
        except json.JSONDecodeError as error:
            raise CodexAgentError(f"Codex emitted invalid JSONL at line {number}") from error
        if not isinstance(event, dict):
            raise CodexAgentError(f"Codex emitted a non-object event at line {number}")
        events.append(event)
        if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
            raw_usage = event["usage"]
            usage = {
                "inputTokens": int(raw_usage.get("input_tokens", 0)),
                "cachedInputTokens": int(raw_usage.get("cached_input_tokens", 0)),
                "outputTokens": int(raw_usage.get("output_tokens", 0)),
                "reasoningOutputTokens": int(raw_usage.get("reasoning_output_tokens", 0)),
            }
        item = event.get("item")
        if (
            event.get("type") == "item.completed"
            and isinstance(item, dict)
            and item.get("type") == "agent_message"
            and isinstance(item.get("text"), str)
        ):
            final_message = item["text"]
    return events, usage, final_message


def run_agent(
    document: dict[str, Any],
    request_path: Path,
    catalog_path: Path,
    task_id: str,
    worktree_path: Path,
    receipt_directory: Path,
    codex_bin: str,
    timeout_seconds: int,
) -> tuple[int, Path]:
    task = selected_task(document, task_id)
    _, expected_revision = target_workspace(document)
    worktree = approved_worktree(document, worktree_path, expected_revision)
    receipt_root = receipt_directory.resolve()
    output_root = Path(document["outputs"]["rootPath"]).expanduser().resolve()
    if not within(receipt_root, output_root):
        raise CodexAgentError("receipt directory must remain inside outputs.rootPath")
    receipt_root.mkdir(parents=True, exist_ok=True)

    catalog = load_catalog(catalog_path)
    policy = policy_for_task(document, task_id)
    selection = select_model(
        catalog,
        policy,
        task["modelRole"],
        set(task["requiredCapabilities"]),
    )
    if selection["adapter"] != "cloud-agent":
        raise CodexAgentError("selected model is not available through the Codex cloud-agent adapter")

    writable = task["kind"] in {"discover", "characterize", "design", "implement", "document"}
    command = build_command(codex_bin, selection, worktree, writable)
    prompt = task_prompt(document, task).encode("utf-8")
    started = datetime.now(timezone.utc)
    timed_out = False
    stderr = b""
    try:
        result = subprocess.run(
            command,
            input=prompt,
            cwd=worktree,
            capture_output=True,
            check=False,
            timeout=timeout_seconds,
        )
        stdout, stderr, exit_code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as error:
        timed_out = True
        stdout = error.stdout or b""
        stderr = error.stderr or b""
        exit_code = 124
    completed = datetime.now(timezone.utc)

    events: list[dict[str, Any]] = []
    usage = {"inputTokens": 0, "cachedInputTokens": 0, "outputTokens": 0, "reasoningOutputTokens": 0}
    final_message: str | None = None
    parse_error: str | None = None
    try:
        events, usage, final_message = parse_events(stdout)
    except CodexAgentError as error:
        parse_error = str(error)
        if exit_code == 0:
            exit_code = 1

    changed = changed_paths(worktree) if writable else []
    scope_violations = outside_file_scope(changed, task["fileScope"])
    if scope_violations and exit_code == 0:
        exit_code = 1
        parse_error = "agent changed files outside declared fileScope"

    transcript_path = receipt_root / f"{task_id}.codex.jsonl"
    stderr_path = receipt_root / f"{task_id}.codex.stderr.log"
    final_path = receipt_root / f"{task_id}.codex.final.md"
    transcript_path.write_bytes(stdout)
    stderr_path.write_bytes(stderr)
    final_path.write_text((final_message or "") + ("\n" if final_message else ""), encoding="utf-8")
    receipt = {
        "schemaVersion": 1,
        "request": {"id": document["request"]["id"], "sha256": sha256(request_path.read_bytes())},
        "taskId": task_id,
        "outcome": "succeeded" if exit_code == 0 else "failed",
        "startedAt": started.isoformat(),
        "completedAt": completed.isoformat(),
        "durationMilliseconds": round((completed - started).total_seconds() * 1000, 3),
        "exitCode": exit_code,
        "timedOut": timed_out,
        "parseError": parse_error,
        "changedPaths": changed,
        "fileScopeViolations": scope_violations,
        "modelUsage": {
            "modelRef": selection["modelRef"],
            "provider": selection["provider"],
            "adapter": selection["adapter"],
            "model": selection["model"],
            "reasoningEffort": selection["reasoningEffort"],
            "catalogId": selection["catalogId"],
            "catalogObservedAt": selection["catalogObservedAt"],
            "promotionRef": selection["promotionRef"],
            **usage,
        },
        "artifacts": {
            "transcript": {"path": transcript_path.name, "sha256": sha256(stdout), "events": len(events)},
            "stderr": {"path": stderr_path.name, "sha256": sha256(stderr), "bytes": len(stderr)},
            "finalMessage": {"path": final_path.name, "sha256": sha256(final_path.read_bytes())},
        },
    }
    receipt_path = receipt_root / f"{task_id}.codex.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return exit_code, receipt_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one validated Factory task with Codex")
    parser.add_argument("request", type=Path)
    parser.add_argument("task_id")
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--playbook-root", type=Path, required=True)
    parser.add_argument("--worktree", type=Path, required=True)
    parser.add_argument("--receipt-directory", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=3600)
    args = parser.parse_args()

    request_path = args.request.resolve()
    document = load_request(request_path)
    generic_job = isinstance(document.get("job"), dict)
    validator = load_validator(args.playbook_root.resolve(), generic_job)
    validate = validator.validate_factory_job if generic_job else validator.validate_request_context
    errors, warnings = validate(request_path, check_paths=True)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    codex_bin = shutil.which("codex")
    if not codex_bin:
        print("ERROR: codex executable is not available on PATH", file=sys.stderr)
        return 2
    try:
        exit_code, receipt_path = run_agent(
            document,
            request_path,
            args.catalog.resolve(),
            args.task_id,
            args.worktree,
            args.receipt_directory,
            codex_bin,
            args.timeout_seconds,
        )
    except (CodexAgentError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    print(f"Codex receipt: {receipt_path}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def load_validator(playbook_root: Path, generic_job: bool):
    scripts = playbook_root / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    script = "validate_factory_job.py" if generic_job else "validate_request_context.py"
    path = scripts / script
    spec = importlib.util.spec_from_file_location("factory_request_validator", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load request validator: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_request(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("request context must be an object")
    return value


def target_workspace(document: dict[str, Any]) -> tuple[Path, str]:
    targets = [item for item in document["workspaces"] if item.get("role") == "target"]
    if len(targets) != 1:
        raise ValueError("worker requires exactly one target workspace")
    if targets[0].get("access") != "isolated-write":
        raise ValueError("target workspace is not approved for isolated writes")
    target = Path(targets[0]["rootPath"]).expanduser().resolve()
    if not target.is_dir():
        raise ValueError(f"target workspace does not exist: {target}")
    return target, targets[0]["startingRevision"]


def selected_gate(document: dict[str, Any], gate_id: str) -> dict[str, Any]:
    matches = [gate for gate in document["qualityGates"] if gate.get("id") == gate_id]
    if len(matches) != 1:
        raise ValueError(f"quality gate is not uniquely defined: {gate_id}")
    gate = matches[0]
    if gate.get("execution") != "local-command":
        raise ValueError(f"quality gate is not locally executable: {gate_id}")
    if not gate.get("command"):
        raise ValueError(f"quality gate has no command: {gate_id}")
    return gate


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def approved_worktree(document: dict[str, Any], path: Path, expected_revision: str) -> Path:
    worktree = path.expanduser().resolve()
    if not worktree.is_dir():
        raise ValueError(f"worktree does not exist: {worktree}")
    allowed_roots = [
        Path(item).expanduser().resolve() for item in document["execution"]["allowedWritePaths"]
    ]
    if not any(within(worktree, root) for root in allowed_roots):
        raise ValueError("worktree is outside execution.allowedWritePaths")
    top_level = subprocess.run(
        ["git", "-C", str(worktree), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if top_level.returncode != 0 or Path(top_level.stdout.strip()).resolve() != worktree:
        raise ValueError("execution path is not the root of a Git worktree")
    status = subprocess.run(
        ["git", "-C", str(worktree), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    if status.returncode != 0 or status.stdout.strip():
        raise ValueError("execution worktree must be clean before a deterministic gate")
    revision = subprocess.run(
        ["git", "-C", str(worktree), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if revision.returncode != 0 or revision.stdout.strip() != expected_revision:
        raise ValueError("execution worktree HEAD does not match target startingRevision")
    return worktree


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Execute one declared deterministic gate from a validated Factory request"
    )
    parser.add_argument("request", type=Path)
    parser.add_argument("gate_id")
    parser.add_argument("--playbook-root", type=Path, required=True)
    parser.add_argument("--worktree", type=Path, required=True)
    parser.add_argument("--receipt-directory", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=1800)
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

    gate = selected_gate(document, args.gate_id)
    _, expected_revision = target_workspace(document)
    worktree = approved_worktree(document, args.worktree, expected_revision)
    receipt_directory = args.receipt_directory.resolve()
    output_root = Path(document["outputs"]["rootPath"]).expanduser().resolve()
    if not within(receipt_directory, output_root):
        raise ValueError("receipt directory must remain inside outputs.rootPath")
    receipt_directory.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    timed_out = False
    try:
        result = subprocess.run(
            gate["command"],
            cwd=worktree,
            capture_output=True,
            check=False,
            timeout=args.timeout_seconds,
        )
        output = result.stdout + result.stderr
        exit_code = result.returncode
    except subprocess.TimeoutExpired as error:
        timed_out = True
        output = (error.stdout or b"") + (error.stderr or b"")
        exit_code = 124
    completed = datetime.now(timezone.utc)

    log_path = receipt_directory / f"{args.gate_id}.log"
    log_path.write_bytes(output)
    receipt = {
        "schemaVersion": 1,
        "request": {
            "id": document["request"]["id"],
            "sha256": sha256(request_path.read_bytes()),
        },
        "gateId": args.gate_id,
        "command": gate["command"],
        "workingDirectory": worktree.as_posix(),
        "startedAt": started.isoformat(),
        "completedAt": completed.isoformat(),
        "durationMilliseconds": round((completed - started).total_seconds() * 1000, 3),
        "exitCode": exit_code,
        "timedOut": timed_out,
        "output": {"path": log_path.name, "sha256": sha256(output), "bytes": len(output)},
    }
    receipt_path = receipt_directory / f"{args.gate_id}.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.buffer.write(output)
    print(f"Gate receipt: {receipt_path}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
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
    execution = gate.get("execution")
    if execution not in {"local-command", "github-publish"}:
        raise ValueError(f"quality gate is not locally executable: {gate_id}")
    if execution == "local-command" and not gate.get("command"):
        raise ValueError(f"quality gate has no command: {gate_id}")
    if execution == "github-publish" and not isinstance(gate.get("github"), dict):
        raise ValueError(f"quality gate has no github publish config: {gate_id}")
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


def approved_publish_worktree(document: dict[str, Any], path: Path, expected_revision: str) -> Path:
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
    revision = subprocess.run(
        ["git", "-C", str(worktree), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if revision.returncode != 0 or revision.stdout.strip() != expected_revision:
        raise ValueError("execution worktree HEAD does not match target startingRevision")
    return worktree


def run_checked(command: list[str], cwd: Path) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(command, cwd=cwd, capture_output=True, check=False)
    if result.returncode != 0:
        rendered = " ".join(command)
        raise ValueError(f"command failed ({result.returncode}): {rendered}\n{(result.stdout + result.stderr).decode('utf-8', errors='replace')}")
    return result


def git_has_changes(worktree: Path) -> bool:
    status = subprocess.run(
        ["git", "-C", str(worktree), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    if status.returncode != 0:
        raise ValueError("cannot inspect git status before publish")
    return bool(status.stdout.strip())


def branch_exists_local(worktree: Path, branch: str) -> bool:
    check = subprocess.run(
        ["git", "-C", str(worktree), "show-ref", "--verify", f"refs/heads/{branch}"],
        capture_output=True,
        check=False,
    )
    return check.returncode == 0


def branch_exists_remote(worktree: Path, remote: str, branch: str) -> bool:
    check = subprocess.run(
        ["git", "-C", str(worktree), "ls-remote", "--exit-code", "--heads", remote, branch],
        capture_output=True,
        check=False,
    )
    return check.returncode == 0


def gh_available() -> bool:
    return shutil.which("gh") is not None


def execute_github_publish(gate: dict[str, Any], worktree: Path) -> dict[str, Any]:
    config = gate["github"]
    remote = str(config.get("remote", "origin"))
    branch = str(config["branch"])
    commit_message = str(config["commitMessage"])
    create_pr = bool(config.get("createPullRequest", False))
    require_pr = bool(config.get("requirePullRequest", False))
    base = str(config.get("base", "main"))
    title = str(config.get("title") or f"{gate['id']}: automated draft")
    body = str(config.get("body", ""))
    draft = bool(config.get("draft", True))

    if branch_exists_local(worktree, branch):
        run_checked(["git", "switch", branch], worktree)
    else:
        run_checked(["git", "switch", "-c", branch], worktree)

    changed_before_commit = git_has_changes(worktree)
    if changed_before_commit:
        run_checked(["git", "add", "-A"], worktree)
        run_checked(["git", "commit", "-m", commit_message], worktree)

    run_checked(["git", "push", "-u", remote, branch], worktree)
    commit_sha = subprocess.run(
        ["git", "-C", str(worktree), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()

    pr_url: str | None = None
    pr_error: str | None = None
    if create_pr:
        if not gh_available():
            pr_error = "gh CLI is not available"
        else:
            command = [
                "gh",
                "pr",
                "create",
                "--base",
                base,
                "--head",
                branch,
                "--title",
                title,
            ]
            if draft:
                command.append("--draft")
            if body:
                command.extend(["--body", body])
            else:
                command.extend(["--body", "Automated factory draft PR."])
            created = subprocess.run(command, cwd=worktree, capture_output=True, text=True, check=False)
            if created.returncode == 0:
                output_lines = [line.strip() for line in created.stdout.splitlines() if line.strip()]
                pr_url = next(
                    (line for line in reversed(output_lines) if line.startswith("https://")), None
                )
                if pr_url is None:
                    pr_error = "unable to parse pull request URL from gh pr create output"
            else:
                pr_error = (created.stdout + created.stderr).strip()

    if require_pr and not pr_url:
        reason = pr_error or "pull request creation is required but no PR URL was produced"
        raise ValueError(reason)

    return {
        "remote": remote,
        "branch": branch,
        "base": base,
        "commitSha": commit_sha,
        "committed": changed_before_commit,
        "pushed": branch_exists_remote(worktree, remote, branch),
        "pullRequestUrl": pr_url,
        "pullRequestError": pr_error,
    }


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
    if gate.get("execution") == "github-publish":
        worktree = approved_publish_worktree(document, args.worktree, expected_revision)
    else:
        worktree = approved_worktree(document, args.worktree, expected_revision)
    receipt_directory = args.receipt_directory.resolve()
    output_root = Path(document["outputs"]["rootPath"]).expanduser().resolve()
    if not within(receipt_directory, output_root):
        raise ValueError("receipt directory must remain inside outputs.rootPath")
    receipt_directory.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    timed_out = False
    publish_details: dict[str, Any] | None = None
    try:
        if gate.get("execution") == "github-publish":
            publish_details = execute_github_publish(gate, worktree)
            output = (
                f"GITHUB_PUBLISH_OK branch={publish_details['branch']} remote={publish_details['remote']}\n"
            ).encode("utf-8")
            if publish_details.get("pullRequestUrl"):
                output += f"PR={publish_details['pullRequestUrl']}\n".encode("utf-8")
            exit_code = 0
        else:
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
    except ValueError as error:
        output = str(error).encode("utf-8") + b"\n"
        exit_code = 1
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
        "command": gate.get("command", ["github-publish"]),
        "workingDirectory": worktree.as_posix(),
        "startedAt": started.isoformat(),
        "completedAt": completed.isoformat(),
        "durationMilliseconds": round((completed - started).total_seconds() * 1000, 3),
        "exitCode": exit_code,
        "timedOut": timed_out,
        "output": {"path": log_path.name, "sha256": sha256(output), "bytes": len(output)},
    }
    if publish_details is not None:
        receipt["githubPublish"] = publish_details
    receipt_path = receipt_directory / f"{args.gate_id}.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.buffer.write(output)
    print(f"Gate receipt: {receipt_path}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

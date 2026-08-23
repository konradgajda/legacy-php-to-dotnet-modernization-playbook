#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


PACK_ROOT = Path(__file__).resolve().parent.parent
RECEIPT_NAME = re.compile(r"^[a-z][a-zA-Z0-9-]+$")


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_state(repository: Path) -> dict[str, Any]:
    if not repository.is_dir():
        return {"revision": "unavailable", "dirty": None}
    revision = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if revision.returncode != 0:
        return {"revision": "unavailable", "dirty": None}
    status = subprocess.run(
        ["git", "-C", str(repository), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "revision": revision.stdout.strip(),
        "dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
    }


def profile_identity(target_root: Path, slice_directory: Path) -> dict[str, str]:
    review = load_json(slice_directory / "design-review.json")
    profile_id = review.get("architecture", {}).get("selectedProfile")
    if not isinstance(profile_id, str) or not profile_id.strip():
        raise ValueError("design-review.json must select a target profile before evidence is recorded")
    candidates = [target_root / "profiles" / f"{profile_id}.yaml", PACK_ROOT / "profiles" / f"{profile_id}.yaml"]
    profile_path = next((path for path in candidates if path.is_file()), None)
    if profile_path is None:
        raise ValueError(f"selected target profile is unavailable: {profile_id}")
    document = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    profile = document.get("profile", {}) if isinstance(document, dict) else {}
    version = profile.get("version")
    if not isinstance(version, str):
        raise ValueError(f"selected target profile has no version: {profile_path}")
    reviewed_version = review.get("architecture", {}).get("selectedProfileVersion")
    if reviewed_version != version:
        raise ValueError(
            f"design review selects {profile_id} version {reviewed_version}; available profile is {version}"
        )
    return {"id": profile_id, "version": version, "sha256": sha256_file(profile_path)}


def canonical_receipt_hash(receipt: dict[str, Any]) -> str:
    unsigned = {key: value for key, value in receipt.items() if key != "receiptSha256"}
    encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(encoded)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a migration check and write a tamper-evident evidence receipt")
    parser.add_argument("slice_directory", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--artifact", action="append", default=[], type=Path)
    args, command = parser.parse_known_args()

    if not RECEIPT_NAME.fullmatch(args.name):
        parser.error("--name must start with a lowercase letter and contain letters, digits, or hyphens")
    command = command[1:] if command[:1] == ["--"] else command
    if not command:
        parser.error("provide a command after '--'")

    slice_directory = args.slice_directory.resolve()
    if not (slice_directory / "design-review.json").is_file():
        parser.error(f"slice design review not found: {slice_directory}")
    try:
        target_root = slice_directory.parents[2]
    except IndexError:
        parser.error("slice directory must be under <target>/migration/slices/<slice-id>")

    pack_path = target_root / ".migration-factory/pack.json"
    if not pack_path.is_file():
        pack_path = PACK_ROOT / "pack.json"
    pack = load_json(pack_path)
    profile = profile_identity(target_root, slice_directory)
    migration_input_path = target_root / "migration/input.json"
    migration_input = load_json(migration_input_path) if migration_input_path.is_file() else {}
    legacy_repository = Path(str(migration_input.get("legacyRepository", ""))).expanduser()

    started_at = datetime.now(timezone.utc)
    result = subprocess.run(command, cwd=target_root, capture_output=True, check=False)
    completed_at = datetime.now(timezone.utc)
    output = result.stdout + result.stderr

    receipts_directory = slice_directory / "evidence/receipts"
    receipts_directory.mkdir(parents=True, exist_ok=True)
    log_path = receipts_directory / f"{args.name}.log"
    log_path.write_bytes(output)

    artifact_hashes: dict[str, str] = {}
    for raw_artifact in args.artifact:
        artifact = raw_artifact if raw_artifact.is_absolute() else slice_directory / raw_artifact
        resolved = artifact.resolve()
        if slice_directory not in resolved.parents and resolved != slice_directory:
            raise ValueError(f"artifact must remain inside the slice: {raw_artifact}")
        if not resolved.is_file():
            raise ValueError(f"artifact does not exist: {raw_artifact}")
        artifact_hashes[resolved.relative_to(slice_directory).as_posix()] = sha256_file(resolved)

    receipt: dict[str, Any] = {
        "schemaVersion": pack.get("evidenceReceiptSchemaVersion", 1),
        "name": args.name,
        "command": command,
        "workingDirectory": target_root.as_posix(),
        "startedAt": started_at.isoformat(),
        "completedAt": completed_at.isoformat(),
        "durationMilliseconds": round((completed_at - started_at).total_seconds() * 1000, 3),
        "exitCode": result.returncode,
        "pack": {"id": pack.get("id"), "version": pack.get("version")},
        "requestContext": {
            key: migration_input.get("requestContext", {}).get(key)
            for key in ("requestId", "revision", "maximumPhase")
        },
        "profile": profile,
        "source": git_state(legacy_repository),
        "target": git_state(target_root),
        "output": {
            "path": log_path.relative_to(slice_directory).as_posix(),
            "sha256": sha256_bytes(output),
            "bytes": len(output),
        },
        "artifacts": artifact_hashes,
    }
    receipt["receiptSha256"] = canonical_receipt_hash(receipt)
    receipt_path = receipts_directory / f"{args.name}.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.buffer.write(output)
    print(f"Evidence receipt: {receipt_path}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

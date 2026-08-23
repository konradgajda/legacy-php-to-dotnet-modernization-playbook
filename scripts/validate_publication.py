#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Pattern


EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    ".vs",
    ".vscode",
    "TestResults",
    "bin",
    "coverage",
    "node_modules",
    "obj",
    "vendor",
}
EXCLUDED_FILES = {".publication-denylist.local"}
MAX_FILE_BYTES = 2_000_000
PRIVATE_KNOWLEDGE_FILENAMES = {
    "chunks.jsonl",
    "embedding-manifest.json",
    "embeddings.npz",
    "repository-references.jsonl",
}

BUILT_IN_RULES: tuple[tuple[str, Pattern[str]], ...] = (
    ("Unix workstation path", re.compile(r"/(?:home|Users)/[^/\s]+/")),
    ("Windows workstation path", re.compile(r"\b[A-Za-z]:[\\/]Users[\\/][^\\/\s]+[\\/]")),
    (
        "Private or internal URL",
        re.compile(
            r"https?://[^/\s]+\.(?:corp|internal|lan|local)(?::\d+)?(?:[/\s]|$)",
            re.IGNORECASE,
        ),
    ),
    ("Private key material", re.compile(r"-----BEGIN (?:EC |OPENSSH |RSA )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)

# Exact, public container-internal paths are not workstation identities. Keep this
# list narrow so a real user home path is still rejected by the built-in rule.
PUBLIC_RUNTIME_PATHS: tuple[Pattern[str], ...] = (
    re.compile("/" + r"home/node/\.n8n(?:[/\s:]|$)"),
)


def load_deny_terms(root: Path, command_line_terms: list[str]) -> list[str]:
    terms = [term.strip() for term in command_line_terms if term.strip()]
    terms.extend(
        term.strip()
        for term in os.environ.get("PUBLICATION_DENYLIST", "").split(",")
        if term.strip()
    )
    denylist_path = root / ".publication-denylist.local"
    if denylist_path.is_file():
        terms.extend(
            line.strip()
            for line in denylist_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
    return sorted(set(terms), key=str.casefold)


def iter_text_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.name in EXCLUDED_FILES:
            continue
        if any(part in EXCLUDED_DIRECTORIES for part in path.relative_to(root).parts):
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            yield path, path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue


def find_private_knowledge_artifacts(root: Path) -> list[str]:
    violations: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRECTORIES for part in relative.parts):
            continue
        is_generated_artifact = path.name in PRIVATE_KNOWLEDGE_FILENAMES
        is_completed_source_manifest = path.name == "source.yaml" and path.parent.parent.name == "sources"
        if is_generated_artifact or is_completed_source_manifest:
            violations.append(f"{relative}: private book-derived knowledge artifact")
    return violations


def find_violations(root: Path, deny_terms: list[str]) -> list[str]:
    violations = find_private_knowledge_artifacts(root)
    deny_patterns = [(term, re.compile(re.escape(term), re.IGNORECASE)) for term in deny_terms]
    for path, text in iter_text_files(root):
        relative = path.relative_to(root)
        for line_number, line in enumerate(text.splitlines(), start=1):
            publication_line = line
            for allowed_path in PUBLIC_RUNTIME_PATHS:
                publication_line = allowed_path.sub("<public-runtime-path>", publication_line)
            for rule_name, pattern in BUILT_IN_RULES:
                if pattern.search(publication_line):
                    violations.append(f"{relative}:{line_number}: {rule_name}")
            for term, pattern in deny_patterns:
                if pattern.search(line):
                    violations.append(f"{relative}:{line_number}: denylisted term '{term}'")
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate repository publication safety")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument(
        "--deny-term",
        action="append",
        default=[],
        help="Case-insensitive organization/customer term to reject; may be repeated",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"ERROR: repository root does not exist: {root}", file=sys.stderr)
        return 2

    violations = find_violations(root, load_deny_terms(root, args.deny_term))
    for violation in violations:
        print(f"ERROR: {violation}")
    if violations:
        print(f"Publication validation failed: {len(violations)} violation(s)")
        return 1
    print(f"Publication validation passed: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

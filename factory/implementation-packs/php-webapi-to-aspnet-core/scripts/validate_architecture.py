#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import yaml

PACK_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE = PACK_ROOT / "profiles/aspnet-core-ef-v1.yaml"
SUPPORTED_COVERAGE = {
    "application_port_review",
    "async_cancellation_review",
    "compatibility_evidence",
    "controller_dependencies",
    "deferred_capability_gate",
    "design_gate",
    "forbidden_frameworks",
    "observability_gate",
    "post_write_reread_review",
    "project_dependency_graph",
    "pure_mapping_review",
    "save_changes_location",
    "system_time_scan",
    "transport_neutral_application",
    "transport_type_review",
    "write_outcome_review",
}


def load_profile(path: Path) -> tuple[dict[str, set[str]], dict[str, tuple[str, ...]]]:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ValueError(f"cannot load target profile {path}: {error}") from error
    if not isinstance(document, dict):
        raise ValueError(f"target profile must be a mapping: {path}")

    projects = document.get("projects")
    if not isinstance(projects, dict) or not projects:
        raise ValueError("target profile projects must be a non-empty mapping")

    allowed_references: dict[str, set[str]] = {}
    forbidden_packages: dict[str, tuple[str, ...]] = {}
    known_roles = set(projects)
    for role, raw_project in projects.items():
        if not isinstance(role, str) or not isinstance(raw_project, dict):
            raise ValueError("each target profile project must be a named mapping")
        references = raw_project.get("may_reference")
        packages = raw_project.get("forbidden_packages")
        if not isinstance(references, list) or not all(isinstance(item, str) for item in references):
            raise ValueError(f"projects.{role}.may_reference must be a string array")
        if not isinstance(packages, list) or not all(isinstance(item, str) for item in packages):
            raise ValueError(f"projects.{role}.forbidden_packages must be a string array")
        unknown = sorted(set(references) - known_roles)
        if unknown:
            raise ValueError(f"projects.{role} references unknown roles: {', '.join(unknown)}")
        allowed_references[role] = set(references)
        forbidden_packages[role] = tuple(packages)

    rules = document.get("architecture_rules")
    rule_ids = {
        rule.get("id")
        for rule in rules or []
        if isinstance(rule, dict) and isinstance(rule.get("id"), str)
    }
    coverage = document.get("validation", {}).get("rule_coverage")
    if not isinstance(coverage, dict):
        raise ValueError("validation.rule_coverage must be a mapping")
    missing_coverage = sorted(rule_ids - set(coverage))
    unknown_coverage = sorted(set(coverage) - rule_ids)
    unsupported = sorted({value for value in coverage.values() if value not in SUPPORTED_COVERAGE})
    if missing_coverage:
        raise ValueError(f"architecture rules without validation coverage: {', '.join(missing_coverage)}")
    if unknown_coverage:
        raise ValueError(f"validation coverage references unknown rules: {', '.join(unknown_coverage)}")
    if unsupported:
        raise ValueError(f"unsupported validation coverage handlers: {', '.join(unsupported)}")

    return allowed_references, forbidden_packages


def project_role(project: Path, roles: set[str]) -> str | None:
    name = project.stem
    for role in sorted(roles, key=len, reverse=True):
        if name == role or name.endswith(f".{role}"):
            return role
    return None


def reference_role(include: str, roles: set[str]) -> str | None:
    return project_role(Path(include.replace("\\", "/")), roles)


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def scan_projects(
    root: Path,
    allowed_references: dict[str, set[str]],
    forbidden_packages: dict[str, tuple[str, ...]],
    errors: list[str],
) -> None:
    roles = set(allowed_references)
    for project in sorted((root / "src").glob("**/*.csproj")):
        role = project_role(project, roles)
        if role is None:
            errors.append(f"ARCH015 {project.relative_to(root)}: unknown source project role")
            continue

        tree = ET.parse(project)
        references = [element.get("Include", "") for element in tree.findall(".//ProjectReference")]
        for include in references:
            referenced_role = reference_role(include, roles)
            if referenced_role is None or referenced_role not in allowed_references[role]:
                errors.append(
                    f"ARCH015 {project.relative_to(root)}: {role} may not reference {include}"
                )

        packages = [element.get("Include", "") for element in tree.findall(".//PackageReference")]
        for package in packages:
            if any(package.startswith(prefix) for prefix in forbidden_packages.get(role, ())):
                errors.append(
                    f"ARCH003 {project.relative_to(root)}: {role} may not reference package {package}"
                )


def report_matches(
    root: Path,
    path: Path,
    text: str,
    pattern: re.Pattern[str],
    rule: str,
    message: str,
    destination: list[str],
) -> None:
    for match in pattern.finditer(text):
        destination.append(
            f"{rule} {path.relative_to(root)}:{line_number(text, match.start())}: {message}"
        )


def scan_sources(root: Path, errors: list[str], warnings: list[str]) -> None:
    source_files = sorted((root / "src").glob("**/*.cs"))
    for path in source_files:
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")

        if "/Controllers/" in f"/{relative}":
            report_matches(
                root,
                path,
                text,
                re.compile(
                    r"\bDbContext\b|\bI[A-Za-z0-9]*(?:Repository|Reader|Writer|Store|Gateway|Client)\b|"
                    r"Infrastructure\.(?:Persistence|Integrations)"
                ),
                "ARCH001",
                "controller accesses persistence instead of one application use case",
                errors,
            )
            if text.count("=>") > 12:
                warnings.append(
                    f"DESIGN004 {relative}: controller has more than 12 switch arms; consider a tested HTTP result mapper"
                )

        if ".Application/" in relative or ".Domain/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"Microsoft\.AspNetCore|Microsoft\.EntityFrameworkCore|\bIActionResult\b"),
                "ARCH003",
                "Application and Domain must remain independent of ASP.NET Core and EF Core",
                errors,
            )

        if ".Application/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"using\s+[A-Za-z0-9_.]+\.Contracts(?:\.|;)|\bJsonPropertyName\b"),
                "DESIGN001",
                "Application must use transport-neutral input and result models",
                errors,
            )

        if ".Contracts/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"public\s+[A-Za-z0-9_?<>.,\[\]]+\s+[A-Z][A-Z0-9_]{2,}\s*\{"),
                "DESIGN007",
                "prefer idiomatic C# property names with JsonPropertyName for legacy wire casing",
                warnings,
            )

        if "Infrastructure.Persistence" not in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"\bSaveChanges(?:Async)?\s*\("),
                "ARCH004",
                "SaveChanges belongs to Infrastructure.Persistence",
                errors,
            )

        report_matches(
            root,
            path,
            text,
            re.compile(r"\bDateTime(?:Offset)?\.(?:UtcNow|Now|Today)\b"),
            "DESIGN006",
            "inject TimeProvider or an application clock port instead of reading system time directly",
            errors,
        )

        report_matches(
            root,
            path,
            text,
            re.compile(r"\b(?:updated|entity|record|payload|response|result)!\."),
            "DESIGN002",
            "null-forgiving post-operation dereference hides a race or missing outcome",
            warnings,
        )

        if "/Binding/" in f"/{relative}" and "HttpRequest" in text:
            warnings.append(
                f"DESIGN005 {relative}: custom request binding requires a documented compatibility ID and contract tests"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate migration target architecture")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--strict-warnings", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    if not (root / "src").is_dir():
        print(f"ERROR: source directory not found: {root / 'src'}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    try:
        allowed_references, forbidden_packages = load_profile(args.profile.resolve())
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    scan_projects(root, allowed_references, forbidden_packages, errors)
    scan_sources(root, errors, warnings)

    for warning in warnings:
        print(f"WARNING {warning}")
    for error in errors:
        print(f"ERROR {error}")

    if errors or (warnings and args.strict_warnings):
        print(f"Architecture validation failed: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1

    print(f"Architecture validation passed: {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

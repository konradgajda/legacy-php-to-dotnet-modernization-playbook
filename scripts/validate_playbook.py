from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "factory/profiles/aspnet-migration-v1/target-profile.yaml"
COMPATIBILITY_RULES_PATH = ROOT / "factory/rules/compatibility-rules.yaml"

REQUIRED_FILES = (
    ROOT / "AGENTS.md",
    ROOT / ".github/copilot-instructions.md",
    ROOT / "docs/00-technology-agnostic-core.md",
    ROOT / "docs/02a-authentication-and-authorization.md",
    ROOT / "docs/02b-data-and-schema-coexistence.md",
    ROOT / "docs/02c-routing-and-observability.md",
    ROOT / "docs/03b-non-http-workloads.md",
    ROOT / "docs/05b-canonical-response-comparison.md",
    ROOT / "docs/06a-incident-and-data-recovery.md",
    ROOT / "templates/workload-specification.md",
    ROOT / "templates/migration-traceability-matrix.md",
    ROOT / "templates/migration-learning-record.md",
    ROOT / "factory/README.md",
    PROFILE_PATH,
    ROOT / "factory/profiles/aspnet-migration-v1/dependency-rules.md",
    COMPATIBILITY_RULES_PATH,
    ROOT / "factory/templates/dotnet-migration-solution/GoldenMigration.sln",
    ROOT / "factory/templates/dotnet-migration-solution/README.md",
    ROOT / (
        "factory/templates/dotnet-migration-solution/tests/"
        "GoldenMigration.Architecture.Tests/Program.cs"
    ),
)

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\((?P<target>[^)]+)\)")
MERMAID_BLOCK = re.compile(
    r"```mermaid\s*\n(?P<code>.*?)\n```",
    re.IGNORECASE | re.DOTALL,
)
MERMAID_THEME_OVERRIDE = re.compile(
    r"^\s*(?:style|classDef)\b|%%\{init|themeVariables",
    re.IGNORECASE | re.MULTILINE,
)
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "command:", "#")


def load_yaml(path: Path, errors: list[str]) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exception:
        errors.append(f"{path.relative_to(ROOT)}: invalid YAML: {exception}")
        return None


def validate_required_files(errors: list[str]) -> None:
    for path in REQUIRED_FILES:
        if not path.is_file():
            errors.append(f"Missing required file: {path.relative_to(ROOT)}")


def validate_yaml_syntax(errors: list[str]) -> None:
    yaml_paths = sorted((*ROOT.rglob("*.yaml"), *ROOT.rglob("*.yml")))
    for path in yaml_paths:
        load_yaml(path, errors)


def require_mapping(value: Any, location: str, errors: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{location}: expected a mapping")
        return {}
    return value


def validate_profile(errors: list[str]) -> None:
    document = require_mapping(load_yaml(PROFILE_PATH, errors), str(PROFILE_PATH), errors)
    profile = require_mapping(document.get("profile"), "target-profile.yaml: profile", errors)

    for key in (
        "id",
        "type",
        "version",
        "kernel_compatibility",
        "status",
        "description",
    ):
        if not profile.get(key):
            errors.append(f"target-profile.yaml: profile.{key} is required")

    if profile.get("type") != "target":
        errors.append("target-profile.yaml: profile.type must be target")

    projects = document.get("projects")
    if not isinstance(projects, list) or not projects:
        errors.append("target-profile.yaml: projects must be a non-empty list")
        return

    project_names: list[str] = []
    for index, project_value in enumerate(projects):
        project = require_mapping(
            project_value,
            f"target-profile.yaml: projects[{index}]",
            errors,
        )
        name = project.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"target-profile.yaml: projects[{index}].name is required")
            continue
        project_names.append(name)
        if not isinstance(project.get("owns"), list) or not project["owns"]:
            errors.append(f"target-profile.yaml: {name}.owns must be a non-empty list")
        for key in ("allowed_project_dependencies", "forbidden_packages"):
            if not isinstance(project.get(key), list):
                errors.append(f"target-profile.yaml: {name}.{key} must be a list")

    duplicate_names = sorted({name for name in project_names if project_names.count(name) > 1})
    if duplicate_names:
        errors.append(f"target-profile.yaml: duplicate projects: {', '.join(duplicate_names)}")

    known_projects = set(project_names)
    for project_value in projects:
        if not isinstance(project_value, dict):
            continue
        name = project_value.get("name", "<unknown>")
        dependencies = project_value.get("allowed_project_dependencies", [])
        if not isinstance(dependencies, list):
            continue
        unknown = sorted(set(dependencies) - known_projects)
        if unknown:
            errors.append(
                f"target-profile.yaml: {name} has unknown dependencies: {', '.join(unknown)}"
            )

    rules = document.get("architecture_rules")
    if not isinstance(rules, list) or not rules:
        errors.append("target-profile.yaml: architecture_rules must be a non-empty list")
    else:
        validate_unique_rule_ids(rules, "target-profile.yaml", errors)

    validation = require_mapping(
        document.get("validation"),
        "target-profile.yaml: validation",
        errors,
    )
    commands = require_mapping(
        validation.get("commands"),
        "target-profile.yaml: validation.commands",
        errors,
    )
    for command in ("restore", "build", "test"):
        if not commands.get(command):
            errors.append(f"target-profile.yaml: validation.commands.{command} is required")

    compatibility = require_mapping(
        document.get("compatibility"),
        "target-profile.yaml: compatibility",
        errors,
    )
    rules_file = compatibility.get("rules_file")
    if isinstance(rules_file, str):
        resolved_rules = (PROFILE_PATH.parent / rules_file).resolve()
        if not resolved_rules.is_file():
            errors.append(f"target-profile.yaml: compatibility rules file not found: {rules_file}")
    else:
        errors.append("target-profile.yaml: compatibility.rules_file is required")


def validate_unique_rule_ids(
    rules: list[Any],
    location: str,
    errors: list[str],
) -> None:
    rule_ids: list[str] = []
    for index, rule_value in enumerate(rules):
        rule = require_mapping(rule_value, f"{location}: rules[{index}]", errors)
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not rule_id:
            errors.append(f"{location}: rules[{index}].id is required")
            continue
        rule_ids.append(rule_id)
        if not rule.get("rule"):
            errors.append(f"{location}: rule {rule_id} has no rule text")
        if rule.get("severity") not in {"warning", "error"}:
            errors.append(f"{location}: rule {rule_id} has invalid severity")

    duplicate_ids = sorted({rule_id for rule_id in rule_ids if rule_ids.count(rule_id) > 1})
    if duplicate_ids:
        errors.append(f"{location}: duplicate rule IDs: {', '.join(duplicate_ids)}")


def validate_compatibility_rules(errors: list[str]) -> None:
    document = require_mapping(
        load_yaml(COMPATIBILITY_RULES_PATH, errors),
        str(COMPATIBILITY_RULES_PATH),
        errors,
    )
    required_metadata = document.get("required_metadata")
    expected_metadata = {
        "migration_id",
        "legacy_behavior",
        "owner",
        "test_reference",
        "removal_criterion",
    }
    if not isinstance(required_metadata, list):
        errors.append("compatibility-rules.yaml: required_metadata must be a list")
    else:
        missing_metadata = sorted(expected_metadata - set(required_metadata))
        if missing_metadata:
            errors.append(
                "compatibility-rules.yaml: missing metadata: "
                + ", ".join(missing_metadata)
            )

    rules = document.get("rules")
    if not isinstance(rules, list) or not rules:
        errors.append("compatibility-rules.yaml: rules must be a non-empty list")
    else:
        validate_unique_rule_ids(rules, "compatibility-rules.yaml", errors)


def link_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and target.endswith(">"):
        return target[1:-1]
    if " " in target:
        target = target.split(" ", 1)[0]
    return target


def validate_markdown_links(errors: list[str]) -> None:
    for source in sorted(ROOT.rglob("*.md")):
        content = source.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK.finditer(content):
            target = link_target(match.group("target"))
            if not target or target.lower().startswith(EXTERNAL_PREFIXES):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (source.parent / unquote(path_part)).resolve()
            if not resolved.exists():
                errors.append(
                    f"{source.relative_to(ROOT)}: broken local link: {target}"
                )


def validate_mermaid_theme_safety(errors: list[str]) -> None:
    for source in sorted(ROOT.rglob("*.md")):
        content = source.read_text(encoding="utf-8")
        for index, match in enumerate(MERMAID_BLOCK.finditer(content), start=1):
            if MERMAID_THEME_OVERRIDE.search(match.group("code")):
                errors.append(
                    f"{source.relative_to(ROOT)}: Mermaid diagram {index} overrides "
                    "theme styling; use renderer defaults for light/dark contrast"
                )


def main() -> int:
    errors: list[str] = []
    validate_required_files(errors)
    validate_yaml_syntax(errors)
    validate_profile(errors)
    validate_compatibility_rules(errors)
    validate_markdown_links(errors)
    validate_mermaid_theme_safety(errors)

    if errors:
        print("Playbook validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Playbook validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

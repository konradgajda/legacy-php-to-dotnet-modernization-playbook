from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "factory/profiles/aspnet-migration-v1/target-profile.yaml"
COMPATIBILITY_RULES_PATH = ROOT / "factory/rules/compatibility-rules.yaml"
IMPLEMENTATION_PACK_PATH = (
    ROOT / "factory/implementation-packs/php-webapi-to-aspnet-core"
)
PACK_SOURCE_PROFILE_PATH = IMPLEMENTATION_PACK_PATH / "profiles/php-legacy-source-v1.yaml"
PACK_TARGET_PROFILE_PATH = IMPLEMENTATION_PACK_PATH / "profiles/aspnet-core-ef-v1.yaml"
PACK_MANIFEST_PATH = IMPLEMENTATION_PACK_PATH / "pack.json"
PLATFORM_PROFILE_PATH = ROOT / "factory/platform-profiles/kubernetes-helm-v1/platform-profile.yaml"
RUNTIME_PROFILE_ROOT = ROOT / "factory/runtime-profiles/hybrid-wsl-v1"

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
    ROOT / "factory/schemas/migration-request-context.schema.json",
    ROOT / "factory/schemas/factory-job-request.schema.json",
    ROOT / "factory/schemas/model-catalog.schema.json",
    ROOT / "factory/schemas/knowledge-source.schema.json",
    ROOT / "factory/schemas/knowledge-chunk.schema.json",
    ROOT / "factory/schemas/knowledge-citation.schema.json",
    ROOT / "factory/schemas/knowledge-repository-reference.schema.json",
    ROOT / "factory/templates/migration-request-context.example.yaml",
    ROOT / "factory/templates/migration-request-context.md",
    ROOT / "factory/templates/factory-job-request.md",
    ROOT / "factory/templates/factory-job-request.website.example.yaml",
    ROOT / "factory/templates/knowledge-source.example.yaml",
    ROOT / "factory/templates/knowledge-chunks.example.json",
    ROOT / "factory/templates/knowledge-citations.example.json",
    ROOT / "factory/tests/test_request_context.py",
    ROOT / "factory/tests/test_knowledge_provenance.py",
    ROOT / "factory/tests/test_knowledge_indexing.py",
    PROFILE_PATH,
    PLATFORM_PROFILE_PATH,
    ROOT / "factory/platform-profiles/kubernetes-helm-v1/README.md",
    RUNTIME_PROFILE_ROOT / "runtime-profile.yaml",
    RUNTIME_PROFILE_ROOT / "README.md",
    RUNTIME_PROFILE_ROOT / ".env.example",
    RUNTIME_PROFILE_ROOT / "compose.yaml",
    RUNTIME_PROFILE_ROOT / "compose.knowledge-gpu.yaml",
    RUNTIME_PROFILE_ROOT / "controller/Dockerfile",
    RUNTIME_PROFILE_ROOT / "controller/factory_controller.py",
    RUNTIME_PROFILE_ROOT / "controller/model_router.py",
    RUNTIME_PROFILE_ROOT / "model-catalog.example.yaml",
    RUNTIME_PROFILE_ROOT / "worker/factory_worker.py",
    RUNTIME_PROFILE_ROOT / "worker/codex_agent.py",
    ROOT / "factory/runtime-profiles/portable-cloud-v1/runtime-profile.yaml",
    ROOT / "factory/runtime-profiles/portable-cloud-v1/model-catalog.example.yaml",
    ROOT / "factory/runtime-profiles/portable-cloud-v1/README.md",
    ROOT / "factory/tests/test_hybrid_runtime.py",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/Dockerfile",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/README.md",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/pack.json",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/requirements.txt",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/scripts/knowledge_factory.py",
    ROOT / "factory/implementation-packs/knowledge-indexing-v1/scripts/knowledge_worker.py",
    RUNTIME_PROFILE_ROOT / "n8n/knowledge-indexing.workflow.json",
    ROOT / "factory/profiles/aspnet-migration-v1/dependency-rules.md",
    COMPATIBILITY_RULES_PATH,
    ROOT / "factory/templates/dotnet-migration-solution/GoldenMigration.sln",
    ROOT / "factory/templates/dotnet-migration-solution/README.md",
    ROOT / (
        "factory/templates/dotnet-migration-solution/tests/"
        "GoldenMigration.Architecture.Tests/Program.cs"
    ),
    IMPLEMENTATION_PACK_PATH / "README.md",
    PACK_MANIFEST_PATH,
    IMPLEMENTATION_PACK_PATH / "requirements.txt",
    IMPLEMENTATION_PACK_PATH / "docs/architecture.md",
    IMPLEMENTATION_PACK_PATH / "docs/migration-workflow.md",
    IMPLEMENTATION_PACK_PATH / "docs/implementation-assessment.md",
    PACK_SOURCE_PROFILE_PATH,
    PACK_TARGET_PROFILE_PATH,
    IMPLEMENTATION_PACK_PATH / "schemas/migration-input.schema.json",
    IMPLEMENTATION_PACK_PATH / "schemas/learning-records.schema.json",
    IMPLEMENTATION_PACK_PATH / "scripts/migration_factory.py",
    IMPLEMENTATION_PACK_PATH / "scripts/validate_slice.py",
    IMPLEMENTATION_PACK_PATH / "scripts/validate_architecture.py",
    IMPLEMENTATION_PACK_PATH / "scripts/record_evidence.py",
    IMPLEMENTATION_PACK_PATH / "scripts/learning_report.py",
    IMPLEMENTATION_PACK_PATH / "scripts/new-migration-solution.sh",
    IMPLEMENTATION_PACK_PATH / "templates/migration-input.example.json",
    IMPLEMENTATION_PACK_PATH / "templates/factory-metrics.json",
    IMPLEMENTATION_PACK_PATH / "templates/learning-records.json",
    IMPLEMENTATION_PACK_PATH / "target-controls/AGENTS.md",
    IMPLEMENTATION_PACK_PATH / "target-controls/.github/copilot-instructions.md",
    ROOT / "factory/implementation-packs/greenfield-website-v1/pack.json",
    ROOT / "factory/implementation-packs/greenfield-website-v1/README.md",
    ROOT / ".github/skills/php-dotnet-migration/SKILL.md",
    ROOT / ".github/agents/php-dotnet-migrator.agent.md",
    ROOT / "scripts/validate_publication.py",
    ROOT / "scripts/validate_request_context.py",
    ROOT / "scripts/validate_factory_job.py",
    ROOT / "scripts/validate_knowledge_bundle.py",
    IMPLEMENTATION_PACK_PATH / (
        "target-controls/.github/instructions/governed-knowledge-retrieval.instructions.md"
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


def validate_json_syntax(errors: list[str]) -> None:
    for path in sorted(ROOT.rglob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exception:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exception}")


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

    assets = require_mapping(document.get("assets"), "target-profile.yaml: assets", errors)
    for name, relative in assets.items():
        if not isinstance(relative, str) or not (PROFILE_PATH.parent / relative).resolve().exists():
            errors.append(f"target-profile.yaml: asset does not exist: {name}={relative}")

    coverage = require_mapping(
        validation.get("rule_coverage"), "target-profile.yaml: validation.rule_coverage", errors
    )
    declared_rules = {
        rule.get("id") for rule in rules or [] if isinstance(rule, dict) and rule.get("id")
    }
    if set(coverage) != declared_rules:
        errors.append("target-profile.yaml: every architecture rule must have exactly one coverage entry")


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


def validate_implementation_pack(errors: list[str]) -> None:
    try:
        pack = json.loads(PACK_MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exception:
        errors.append(f"pack.json: invalid JSON: {exception}")
        pack = {}
    for key in ("id", "version", "kernelCompatibility", "defaultSourceProfile", "defaultTargetProfile"):
        if not pack.get(key):
            errors.append(f"pack.json: {key} is required")

    source_document = require_mapping(
        load_yaml(PACK_SOURCE_PROFILE_PATH, errors),
        str(PACK_SOURCE_PROFILE_PATH),
        errors,
    )
    source_profile = require_mapping(
        source_document.get("profile"),
        "php-legacy-source-v1.yaml: profile",
        errors,
    )
    if source_profile.get("id") != "php-legacy-source-v1":
        errors.append("php-legacy-source-v1.yaml: profile.id must be php-legacy-source-v1")
    if source_profile.get("type") != "source":
        errors.append("php-legacy-source-v1.yaml: profile.type must be source")

    target_document = require_mapping(
        load_yaml(PACK_TARGET_PROFILE_PATH, errors),
        str(PACK_TARGET_PROFILE_PATH),
        errors,
    )
    target_profile = require_mapping(
        target_document.get("profile"),
        "aspnet-core-ef-v1.yaml: profile",
        errors,
    )
    if target_profile.get("id") != "aspnet-core-ef-v1":
        errors.append("aspnet-core-ef-v1.yaml: profile.id must be aspnet-core-ef-v1")
    if target_profile.get("type") != "target":
        errors.append("aspnet-core-ef-v1.yaml: profile.type must be target")

    selection = require_mapping(
        target_document.get("selection"),
        "aspnet-core-ef-v1.yaml: selection",
        errors,
    )
    outcomes = selection.get("outcomes")
    if not isinstance(outcomes, list) or set(outcomes) != {"fit", "adapt", "reject"}:
        errors.append("aspnet-core-ef-v1.yaml: selection.outcomes must be fit, adapt, reject")

    projects = require_mapping(
        target_document.get("projects"),
        "aspnet-core-ef-v1.yaml: projects",
        errors,
    )
    known_projects = set(projects)
    for required_project in ("Api", "CompositionRoot", "Contracts", "Application"):
        if required_project not in known_projects:
            errors.append(f"aspnet-core-ef-v1.yaml: missing required project {required_project}")
    for name, project_value in projects.items():
        project = require_mapping(
            project_value,
            f"aspnet-core-ef-v1.yaml: projects.{name}",
            errors,
        )
        if not isinstance(project.get("owns"), list) or not project["owns"]:
            errors.append(f"aspnet-core-ef-v1.yaml: projects.{name}.owns must be non-empty")
        dependencies = project.get("may_reference")
        if not isinstance(dependencies, list):
            errors.append(
                f"aspnet-core-ef-v1.yaml: projects.{name}.may_reference must be a list"
            )
            continue
        unknown = sorted(set(dependencies) - known_projects)
        if unknown:
            errors.append(
                f"aspnet-core-ef-v1.yaml: projects.{name} has unknown references: "
                + ", ".join(unknown)
            )
        if not isinstance(project.get("forbidden_packages"), list):
            errors.append(
                f"aspnet-core-ef-v1.yaml: projects.{name}.forbidden_packages must be a list"
            )

    rules = target_document.get("architecture_rules")
    if not isinstance(rules, list) or not rules:
        errors.append("aspnet-core-ef-v1.yaml: architecture_rules must be non-empty")
    else:
        rule_ids = [rule.get("id") for rule in rules if isinstance(rule, dict)]
        if len(rule_ids) != len(rules) or any(not rule_id for rule_id in rule_ids):
            errors.append("aspnet-core-ef-v1.yaml: every architecture rule requires an id")
        duplicates = sorted(
            {rule_id for rule_id in rule_ids if rule_ids.count(rule_id) > 1}
        )
        if duplicates:
            errors.append(
                "aspnet-core-ef-v1.yaml: duplicate architecture rule IDs: "
                + ", ".join(duplicates)
            )

        coverage = target_document.get("validation", {}).get("rule_coverage")
        if not isinstance(coverage, dict) or set(coverage) != set(rule_ids):
            errors.append(
                "aspnet-core-ef-v1.yaml: every architecture rule must have exactly one coverage entry"
            )

    assets = target_document.get("assets")
    if not isinstance(assets, dict) or not assets:
        errors.append("aspnet-core-ef-v1.yaml: assets must be a non-empty mapping")
    else:
        for name, relative in assets.items():
            if not isinstance(relative, str) or not (PACK_TARGET_PROFILE_PATH.parent / relative).resolve().exists():
                errors.append(f"aspnet-core-ef-v1.yaml: asset does not exist: {name}={relative}")

    runtime = require_mapping(
        target_document.get("runtime"), "aspnet-core-ef-v1.yaml: runtime", errors
    )
    if runtime.get("target_framework") != "net10.0" or runtime.get("sdk") != "10.0.x":
        errors.append("aspnet-core-ef-v1.yaml: runtime must pin net10.0 and SDK 10.0.x")

    scaffolding = require_mapping(
        target_document.get("scaffolding"), "aspnet-core-ef-v1.yaml: scaffolding", errors
    )
    required_components = scaffolding.get("required_components")
    if not isinstance(required_components, list) or set(required_components) != {
        "Api",
        "CompositionRoot",
        "Contracts",
        "Application",
    }:
        errors.append(
            "aspnet-core-ef-v1.yaml: scaffolding.required_components must define the structural Web API minimum"
        )

    platform_selection = require_mapping(
        target_document.get("platform_selection"),
        "aspnet-core-ef-v1.yaml: platform_selection",
        errors,
    )
    references = platform_selection.get("compatible_reference_profiles")
    if not isinstance(references, list) or not references:
        errors.append(
            "aspnet-core-ef-v1.yaml: platform_selection.compatible_reference_profiles must be non-empty"
        )
    else:
        for reference in references:
            if not isinstance(reference, dict):
                errors.append("aspnet-core-ef-v1.yaml: platform profile reference must be a mapping")
                continue
            relative = reference.get("path")
            if not isinstance(relative, str) or not (
                PACK_TARGET_PROFILE_PATH.parent / relative
            ).resolve().is_file():
                errors.append(
                    f"aspnet-core-ef-v1.yaml: platform profile path not found: {relative}"
                )


def validate_platform_profile(errors: list[str]) -> None:
    document = require_mapping(
        load_yaml(PLATFORM_PROFILE_PATH, errors),
        str(PLATFORM_PROFILE_PATH),
        errors,
    )
    profile = require_mapping(
        document.get("profile"),
        "kubernetes-helm-v1.yaml: profile",
        errors,
    )
    if profile.get("id") != "kubernetes-helm-v1":
        errors.append("kubernetes-helm-v1.yaml: profile.id must be kubernetes-helm-v1")
    if profile.get("type") != "platform":
        errors.append("kubernetes-helm-v1.yaml: profile.type must be platform")
    for field in ("version", "kernel_compatibility", "status", "description"):
        if not profile.get(field):
            errors.append(f"kubernetes-helm-v1.yaml: profile.{field} is required")

    selection = require_mapping(
        document.get("selection"),
        "kubernetes-helm-v1.yaml: selection",
        errors,
    )
    if set(selection.get("outcomes", [])) != {"fit", "adapt", "reject"}:
        errors.append("kubernetes-helm-v1.yaml: selection.outcomes must be fit, adapt, reject")
    if selection.get("requires_organization_approval") is not True:
        errors.append("kubernetes-helm-v1.yaml: organization approval must be required")

    required_sections = (
        "artifact_contract",
        "continuous_integration",
        "helm_contract",
        "configuration_and_secrets",
        "release",
        "rollback_and_recovery",
    )
    for section in required_sections:
        if not isinstance(document.get(section), dict) or not document[section]:
            errors.append(f"kubernetes-helm-v1.yaml: {section} must be a non-empty mapping")
    if not isinstance(document.get("required_evidence"), list) or not document["required_evidence"]:
        errors.append("kubernetes-helm-v1.yaml: required_evidence must be a non-empty list")


def validate_runtime_profile(errors: list[str]) -> None:
    path = RUNTIME_PROFILE_ROOT / "runtime-profile.yaml"
    document = require_mapping(load_yaml(path, errors), str(path), errors)
    profile = require_mapping(document.get("profile"), "hybrid-wsl-v1.yaml: profile", errors)
    expected = {
        "id": "hybrid-wsl-v1",
        "type": "factory-runtime",
        "automation_stage": "assisted-factory",
    }
    for field, value in expected.items():
        if profile.get(field) != value:
            errors.append(f"hybrid-wsl-v1.yaml: profile.{field} must be {value}")
    for field in ("version", "status"):
        if not profile.get(field):
            errors.append(f"hybrid-wsl-v1.yaml: profile.{field} is required")

    topology = require_mapping(
        document.get("topology"), "hybrid-wsl-v1.yaml: topology", errors
    )
    for plane in ("control_plane", "execution_plane"):
        value = require_mapping(
            topology.get(plane), f"hybrid-wsl-v1.yaml: topology.{plane}", errors
        )
        if not isinstance(value.get("responsibilities"), list) or not value["responsibilities"]:
            errors.append(f"hybrid-wsl-v1.yaml: topology.{plane}.responsibilities must be non-empty")

    model_routing = require_mapping(
        document.get("model_routing"), "hybrid-wsl-v1.yaml: model_routing", errors
    )
    required_modes = {"pinned", "preferred-first", "cost-optimized", "quality-first"}
    if set(model_routing.get("selection_modes", [])) != required_modes:
        errors.append("hybrid-wsl-v1.yaml: model_routing.selection_modes is incomplete")
    catalog = require_mapping(
        model_routing.get("catalog"), "hybrid-wsl-v1.yaml: model_routing.catalog", errors
    )
    if catalog.get("stale_default") != "stop":
        errors.append("hybrid-wsl-v1.yaml: stale model catalog must stop by default")

    security = require_mapping(
        document.get("security"), "hybrid-wsl-v1.yaml: security", errors
    )
    invariants = security.get("invariants")
    if not isinstance(invariants, list) or len(invariants) < 5:
        errors.append("hybrid-wsl-v1.yaml: security.invariants must define the trust boundary")
    promotion = require_mapping(
        document.get("promotion"), "hybrid-wsl-v1.yaml: promotion", errors
    )
    if not promotion.get("current_limit") or not isinstance(
        promotion.get("required_exit_evidence"), list
    ):
        errors.append("hybrid-wsl-v1.yaml: promotion limit and exit evidence are required")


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
    validate_json_syntax(errors)
    validate_profile(errors)
    validate_compatibility_rules(errors)
    validate_implementation_pack(errors)
    validate_platform_profile(errors)
    validate_runtime_profile(errors)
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

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = next(
    (
        candidate
        for candidate in (
            ROOT / "factory/schemas/migration-request-context.schema.json",
            ROOT / "schemas/migration-request-context.schema.json",
        )
        if candidate.is_file()
    ),
    ROOT / "factory/schemas/migration-request-context.schema.json",
)
PLACEHOLDER_PATTERN = re.compile(r"TODO_REQUIRED|<required>|CHANGEME", re.IGNORECASE)
FORBIDDEN_SECRET_KEY = re.compile(
    r"^(?:password|passwd|token|apiKey|privateKey|clientSecret|connectionString|credentialValue)$",
    re.IGNORECASE,
)
SECRET_VALUE_PATTERNS = (
    re.compile(r"-----BEGIN (?:EC |OPENSSH |RSA )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)
PHASE_ORDER = {
    "discovery": 0,
    "test-design": 1,
    "design": 2,
    "implementation": 3,
    "review-ready": 4,
}
POLICY_ORDER = {"forbidden": 0, "metadata-only": 1, "redacted": 2, "approved": 3}
REQUIRED_OVERNIGHT_STOPS = {
    "legacy-baseline-unavailable",
    "nondeterministic-tests",
    "secret-required",
    "permission-required",
    "contract-change",
    "destructive-data-change",
    "profile-conflict",
    "business-decision",
    "budget-exhausted",
    "retry-limit",
    "workspace-scope-violation",
    "unapproved-cloud-context",
}
REQUIRED_PROHIBITED_ACTIONS = {
    "merge",
    "history-rewrite",
    "deployment",
    "traffic-cutover",
    "production-data-write",
    "destructive-data-change",
    "contract-change",
    "secret-entry",
    "external-message",
    "permission-escalation",
}
REVIEW_READY_GATES = {"build", "architecture", "contract", "integration", "differential", "security"}


class RequestContextError(ValueError):
    pass


def load_document(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise RequestContextError(f"Request context does not exist: {path}") from error
    except (UnicodeError, yaml.YAMLError) as error:
        raise RequestContextError(f"Cannot parse request context {path}: {error}") from error
    if not isinstance(value, dict):
        raise RequestContextError("Request context must be a YAML or JSON object.")
    return value


def load_schema() -> dict[str, Any]:
    try:
        value = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RequestContextError(f"Cannot load request-context schema: {error}") from error
    if not isinstance(value, dict):
        raise RequestContextError("Request-context schema must be a JSON object.")
    return value


def format_path(parts: Any) -> str:
    return ".".join(str(part) for part in parts) or "request-context"


def validate_schema(document: dict[str, Any], errors: list[str]) -> None:
    schema = load_schema()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for error in sorted(validator.iter_errors(document), key=lambda item: list(item.absolute_path)):
        errors.append(f"{format_path(error.absolute_path)}: {error.message}")


def inspect_sensitive_values(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if FORBIDDEN_SECRET_KEY.fullmatch(str(key)):
                errors.append(f"{child_path}: embedded secret-like fields are forbidden; reference an approved source")
            inspect_sensitive_values(child, child_path, errors)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            inspect_sensitive_values(child, f"{path}[{index}]", errors)
    elif isinstance(value, str):
        if PLACEHOLDER_PATTERN.search(value):
            errors.append(f"{path}: unresolved placeholder is forbidden")
        for pattern in SECRET_VALUE_PATTERNS:
            if pattern.search(value):
                errors.append(f"{path}: possible secret material is forbidden")


def require_unique_ids(items: Any, label: str, errors: list[str]) -> set[str]:
    if not isinstance(items, list):
        return set()
    identifiers = [item.get("id") for item in items if isinstance(item, dict)]
    duplicates = sorted({item for item in identifiers if item and identifiers.count(item) > 1})
    if duplicates:
        errors.append(f"{label}: duplicate IDs: {', '.join(duplicates)}")
    return {item for item in identifiers if isinstance(item, str)}


def is_absolute_like(value: str) -> bool:
    return value.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", value) is not None


def validate_paths(document: dict[str, Any], check_paths: bool, errors: list[str]) -> None:
    implementation_input = document.get("request", {}).get("implementationPack", {}).get("inputFile")
    if isinstance(implementation_input, str):
        if not is_absolute_like(implementation_input):
            errors.append("request.implementationPack.inputFile must be an absolute path")
        elif check_paths and not Path(implementation_input).is_file():
            errors.append(f"request.implementationPack.inputFile does not exist: {implementation_input}")

    for index, workspace in enumerate(document.get("workspaces", [])):
        if not isinstance(workspace, dict):
            continue
        root_path = workspace.get("rootPath")
        label = f"workspaces[{index}]"
        if isinstance(root_path, str):
            if not is_absolute_like(root_path):
                errors.append(f"{label}.rootPath must be absolute")
            elif check_paths and workspace.get("transport") == "local" and not Path(root_path).is_dir():
                errors.append(f"{label}.rootPath does not exist: {root_path}")
        if workspace.get("transport") in {"ssh", "wsl"} and not str(
            workspace.get("hostAlias", "")
        ).strip():
            errors.append(f"{label}.hostAlias is required for SSH or WSL transport")


def validate_dependencies(tasks: list[dict[str, Any]], task_ids: set[str], errors: list[str]) -> None:
    graph: dict[str, list[str]] = {}
    for task in tasks:
        task_id = task.get("id")
        if not isinstance(task_id, str):
            continue
        dependencies = [item for item in task.get("dependsOn", []) if isinstance(item, str)]
        unknown = sorted(set(dependencies) - task_ids)
        if unknown:
            errors.append(f"tasks.{task_id}.dependsOn references unknown tasks: {', '.join(unknown)}")
        if task_id in dependencies:
            errors.append(f"tasks.{task_id} cannot depend on itself")
        graph[task_id] = dependencies

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str) -> None:
        if task_id in visiting:
            errors.append(f"tasks: dependency cycle detected at {task_id}")
            return
        if task_id in visited:
            return
        visiting.add(task_id)
        for dependency in graph.get(task_id, []):
            if dependency in graph:
                visit(dependency)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in graph:
        visit(task_id)


def validate_model_selection(
    document: dict[str, Any], request_path: Path | None, check_paths: bool, task_ids: set[str], errors: list[str]
) -> None:
    policy = document.get("modelRouting", {}).get("selectionPolicy")
    if not isinstance(policy, dict):
        return

    catalog_path = policy.get("catalogPath")
    if isinstance(catalog_path, str):
        candidate = Path(catalog_path)
        if candidate.is_absolute() or ".." in candidate.parts:
            errors.append("modelRouting.selectionPolicy.catalogPath must be a safe path relative to the request")
        elif check_paths and request_path is not None and not (request_path.parent / candidate).is_file():
            errors.append(f"modelRouting.selectionPolicy.catalogPath does not exist: {catalog_path}")

    overrides = [item for item in policy.get("taskOverrides", []) if isinstance(item, dict)]
    override_ids = [item.get("taskId") for item in overrides if isinstance(item.get("taskId"), str)]
    duplicates = sorted({item for item in override_ids if override_ids.count(item) > 1})
    if duplicates:
        errors.append(f"modelRouting.selectionPolicy.taskOverrides has duplicate task IDs: {', '.join(duplicates)}")
    unknown = sorted(set(override_ids) - task_ids)
    if unknown:
        errors.append(
            "modelRouting.selectionPolicy.taskOverrides references unknown tasks: " + ", ".join(unknown)
        )
    has_promotion_condition = isinstance(policy.get("preferredModelCondition"), dict) or any(
        isinstance(item.get("preferredModelCondition"), dict) for item in overrides
    )
    if has_promotion_condition and policy.get("promotionHandling") != "verified-active-only":
        errors.append(
            "modelRouting.selectionPolicy preferred-model promotion conditions require "
            "promotionHandling=verified-active-only"
        )


def validate_gate(gate: dict[str, Any], allowed_prefixes: list[str], errors: list[str]) -> None:
    gate_id = gate.get("id", "<unknown>")
    execution = gate.get("execution")
    required = gate.get("required") is True
    command = gate.get("command")
    if execution == "local-command":
        if not isinstance(command, list) or not command:
            errors.append(f"qualityGates.{gate_id}: local-command requires a command array")
        else:
            rendered = " ".join(str(part) for part in command)
            if allowed_prefixes and not any(
                rendered == prefix or rendered.startswith(f"{prefix} ")
                for prefix in allowed_prefixes
            ):
                errors.append(f"qualityGates.{gate_id}: command is outside execution.allowedCommandPrefixes")
    elif execution == "external-handoff":
        if not str(gate.get("ownerRole", "")).strip() or not str(gate.get("requestReference", "")).strip():
            errors.append(f"qualityGates.{gate_id}: external-handoff requires ownerRole and requestReference")
    elif execution == "github-publish":
        config = gate.get("github")
        if not isinstance(config, dict):
            errors.append(f"qualityGates.{gate_id}: github-publish requires a github object")
            return
        if not str(config.get("branch", "")).strip():
            errors.append(f"qualityGates.{gate_id}: github.branch is required")
        if not str(config.get("commitMessage", "")).strip():
            errors.append(f"qualityGates.{gate_id}: github.commitMessage is required")
        remote = config.get("remote", "origin")
        if not isinstance(remote, str) or not remote.strip():
            errors.append(f"qualityGates.{gate_id}: github.remote must be a non-empty string")
        if gate.get("command") is not None:
            errors.append(f"qualityGates.{gate_id}: github-publish must not define command")
    elif execution == "not-applicable":
        if required:
            errors.append(f"qualityGates.{gate_id}: a required gate cannot be not-applicable")
        if not str(gate.get("reason", "")).strip():
            errors.append(f"qualityGates.{gate_id}: not-applicable requires a reason")


def validate_semantics(
    document: dict[str, Any],
    check_paths: bool,
    errors: list[str],
    warnings: list[str],
    request_path: Path | None = None,
) -> None:
    inspect_sensitive_values(document, "request-context", errors)
    validate_paths(document, check_paths, errors)

    domain_ids = require_unique_ids(document.get("domains"), "domains", errors)
    require_unique_ids(document.get("workspaces"), "workspaces", errors)
    require_unique_ids(document.get("contextSources"), "contextSources", errors)
    task_ids = require_unique_ids(document.get("tasks"), "tasks", errors)
    require_unique_ids(document.get("qualityGates"), "qualityGates", errors)
    require_unique_ids(document.get("openDecisions"), "openDecisions", errors)

    workspaces = [item for item in document.get("workspaces", []) if isinstance(item, dict)]
    roles = {item.get("role") for item in workspaces}
    if "legacy" not in roles or "target" not in roles:
        errors.append("workspaces must declare at least one legacy and one target workspace")
    for workspace in workspaces:
        if workspace.get("role") == "legacy" and workspace.get("access") != "read-only":
            errors.append(f"workspaces.{workspace.get('id')}: legacy workspace must be read-only")

    profiles = document.get("profiles", {})
    platform_decision = profiles.get("platformDecision")
    if platform_decision == "selected" and not isinstance(profiles.get("platform"), dict):
        errors.append("profiles.platform is required when platformDecision is selected")
    if platform_decision != "selected" and isinstance(profiles.get("platform"), dict):
        errors.append("profiles.platform must be omitted unless platformDecision is selected")

    execution = document.get("execution", {})
    maximum_phase = execution.get("maximumPhase")
    tasks = [item for item in document.get("tasks", []) if isinstance(item, dict)]
    if isinstance(execution.get("maxTasks"), int) and len(tasks) > execution["maxTasks"]:
        errors.append("tasks exceed execution.maxTasks")
    for task in tasks:
        task_id = task.get("id", "<unknown>")
        if task.get("domainId") not in domain_ids:
            errors.append(f"tasks.{task_id}.domainId references an unknown domain")
        task_phase = task.get("maximumPhase")
        if task_phase in PHASE_ORDER and maximum_phase in PHASE_ORDER and PHASE_ORDER[task_phase] > PHASE_ORDER[maximum_phase]:
            errors.append(f"tasks.{task_id}.maximumPhase exceeds execution.maximumPhase")
    validate_dependencies(tasks, task_ids, errors)
    validate_model_selection(document, request_path, check_paths, task_ids, errors)

    allowed_prefixes = [item for item in execution.get("allowedCommandPrefixes", []) if isinstance(item, str)]
    gates = [item for item in document.get("qualityGates", []) if isinstance(item, dict)]
    for gate in gates:
        validate_gate(gate, allowed_prefixes, errors)
    if maximum_phase == "review-ready":
        required_gate_ids = {
            gate.get("id") for gate in gates if gate.get("required") is True
        }
        missing = sorted(REVIEW_READY_GATES - required_gate_ids)
        if missing:
            errors.append(f"review-ready execution is missing required gates: {', '.join(missing)}")

    approvals = document.get("approvals", {})
    mode = document.get("request", {}).get("requestedMode")
    autonomy = execution.get("autonomyLevel")
    if mode == "bounded-overnight":
        for field in ("inputReviewed", "dataProcessingApproved"):
            if approvals.get(field) is not True:
                errors.append(f"approvals.{field} must be true for bounded-overnight execution")
        if document.get("dataGovernance", {}).get("localProcessingApproved") is not True:
            errors.append(
                "dataGovernance.localProcessingApproved must be true for bounded-overnight execution"
            )
        missing_stops = sorted(REQUIRED_OVERNIGHT_STOPS - set(document.get("stopConditions", [])))
        if missing_stops:
            errors.append(f"bounded-overnight execution is missing stop conditions: {', '.join(missing_stops)}")
        missing_prohibitions = sorted(REQUIRED_PROHIBITED_ACTIONS - set(execution.get("prohibitedActions", [])))
        if missing_prohibitions:
            errors.append(f"bounded-overnight execution is missing prohibited actions: {', '.join(missing_prohibitions)}")
        if document.get("dataGovernance", {}).get("productionDataAccess") != "forbidden":
            errors.append("bounded-overnight execution forbids production data access")

    if autonomy in {"isolated-write", "external-draft"}:
        if approvals.get("isolatedWritesApproved") is not True:
            errors.append("approvals.isolatedWritesApproved must be true for write autonomy")
        if mode == "bounded-overnight" and execution.get("isolation") != "worktree":
            errors.append("bounded-overnight write autonomy requires worktree isolation")
        if mode == "bounded-overnight" and document.get("outputs", {}).get("changesMode") != "worktree":
            errors.append("bounded-overnight write autonomy requires outputs.changesMode=worktree")
        if not execution.get("allowedWritePaths"):
            errors.append("execution.allowedWritePaths must be non-empty for write autonomy")
    if autonomy == "external-draft" and approvals.get("externalDraftApproved") is not True:
        errors.append("approvals.externalDraftApproved must be true for external-draft autonomy")

    if maximum_phase in {"implementation", "review-ready"}:
        for field in ("testStrategyReviewed", "knownBadDetected", "designGateApproved"):
            if approvals.get(field) is not True:
                errors.append(f"approvals.{field} must be true before implementation")
        for field in ("testStrategyReviewReference", "knownBadEvidenceReference", "designGateEvidenceReference"):
            if not str(approvals.get(field, "")).strip():
                errors.append(f"approvals.{field} is required before implementation")

    governance = document.get("dataGovernance", {})
    cloud_policy = governance.get("cloudProcessing", {}).get("policy")
    supervisor = document.get("modelRouting", {}).get("cloudSupervisor", {})
    if supervisor.get("enabled") is True:
        if approvals.get("cloudUseApproved") is not True:
            errors.append("approvals.cloudUseApproved must be true when cloud supervision is enabled")
        if cloud_policy == "forbidden":
            errors.append("cloud supervision cannot be enabled when dataGovernance.cloudProcessing.policy is forbidden")
        supervisor_policy = supervisor.get("contextPolicy")
        if supervisor_policy in POLICY_ORDER and cloud_policy in POLICY_ORDER and POLICY_ORDER[supervisor_policy] > POLICY_ORDER[cloud_policy]:
            errors.append("modelRouting.cloudSupervisor.contextPolicy is less restrictive than data governance")

    for source in document.get("contextSources", []):
        if not isinstance(source, dict) or source.get("classification") == "public":
            continue
        source_policy = source.get("cloudPolicy")
        if source_policy in POLICY_ORDER and cloud_policy in POLICY_ORDER and POLICY_ORDER[source_policy] > POLICY_ORDER[cloud_policy]:
            errors.append(f"contextSources.{source.get('id')}.cloudPolicy exceeds the approved cloud policy")

    for decision in document.get("openDecisions", []):
        if not isinstance(decision, dict):
            continue
        status = decision.get("status")
        decision_id = decision.get("id", "<unknown>")
        if status == "resolved" and not str(decision.get("resolution", "")).strip():
            errors.append(f"openDecisions.{decision_id}: resolved decisions require a resolution")
        if status == "non-blocking" and not str(decision.get("fallback", "")).strip():
            errors.append(f"openDecisions.{decision_id}: non-blocking decisions require a safe fallback")
        if status == "blocking":
            if mode == "bounded-overnight":
                errors.append(f"openDecisions.{decision_id}: blocking decisions must be resolved before bounded-overnight execution")
            else:
                warnings.append(f"openDecisions.{decision_id} is blocking")


def validate_request_context(path: Path, check_paths: bool = False) -> tuple[list[str], list[str]]:
    document = load_document(path)
    errors: list[str] = []
    warnings: list[str] = []
    validate_schema(document, errors)
    if not errors:
        validate_semantics(document, check_paths, errors, warnings, path)
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Migration Factory request context")
    parser.add_argument("request", type=Path)
    parser.add_argument("--check-paths", action="store_true", help="Require declared local paths to exist")
    args = parser.parse_args()

    try:
        errors, warnings = validate_request_context(args.request, args.check_paths)
    except RequestContextError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print("Migration request context validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Migration request context is valid: {args.request}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

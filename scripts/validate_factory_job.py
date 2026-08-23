#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker

from validate_request_context import (
    POLICY_ORDER,
    RequestContextError,
    inspect_sensitive_values,
    is_absolute_like,
    require_unique_ids,
    validate_dependencies,
    validate_gate,
    validate_model_selection,
)


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "factory/schemas/factory-job-request.schema.json"
REQUIRED_OVERNIGHT_STOPS = {
    "secret-required",
    "permission-required",
    "contract-change",
    "destructive-change",
    "business-decision",
    "budget-exhausted",
    "retry-limit",
    "workspace-scope-violation",
    "unapproved-cloud-context",
    "stale-model-catalog",
    "quality-gate-failure",
    "material-usage-unclear",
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
    "external-publication",
    "permission-escalation",
}


def load_document(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise RequestContextError(f"Factory job request does not exist: {path}") from error
    except (UnicodeError, yaml.YAMLError) as error:
        raise RequestContextError(f"Cannot parse Factory job request {path}: {error}") from error
    if not isinstance(value, dict):
        raise RequestContextError("Factory job request must be a YAML or JSON object")
    return value


def validate_schema(document: dict[str, Any], errors: list[str]) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for error in sorted(validator.iter_errors(document), key=lambda item: list(item.absolute_path)):
        path = ".".join(str(part) for part in error.absolute_path) or "factory-job"
        errors.append(f"{path}: {error.message}")


def validate_semantics(
    document: dict[str, Any], request_path: Path, check_paths: bool, errors: list[str], warnings: list[str]
) -> None:
    inspect_sensitive_values(document, "factory-job", errors)
    workspace_ids = require_unique_ids(document.get("workspaces"), "workspaces", errors)
    require_unique_ids(document.get("materials"), "materials", errors)
    task_ids = require_unique_ids(document.get("tasks"), "tasks", errors)
    require_unique_ids(document.get("qualityGates"), "qualityGates", errors)
    require_unique_ids(document.get("openDecisions"), "openDecisions", errors)

    workspaces = [item for item in document.get("workspaces", []) if isinstance(item, dict)]
    roles = {item.get("role") for item in workspaces}
    if "target" not in roles and "output" not in roles:
        errors.append("workspaces must declare a target or output workspace")
    for index, workspace in enumerate(workspaces):
        role = workspace.get("role")
        if role in {"source", "template"} and workspace.get("access") != "read-only":
            errors.append(f"workspaces.{workspace.get('id')}: source and template workspaces must be read-only")
        root_path = workspace.get("rootPath")
        if isinstance(root_path, str):
            if not is_absolute_like(root_path):
                errors.append(f"workspaces[{index}].rootPath must be absolute")
            elif check_paths and workspace.get("transport") == "local" and not Path(root_path).is_dir():
                errors.append(f"workspaces[{index}].rootPath does not exist: {root_path}")
        if workspace.get("transport") in {"wsl", "ssh"} and not str(
            workspace.get("hostAlias", "")
        ).strip():
            errors.append(f"workspaces[{index}].hostAlias is required for WSL or SSH transport")

    governance_policy = document.get("dataGovernance", {}).get("cloudPolicy")
    for material in document.get("materials", []):
        if not isinstance(material, dict):
            continue
        if material.get("workspaceId") not in workspace_ids:
            errors.append(f"materials.{material.get('id')}.workspaceId references an unknown workspace")
        material_policy = material.get("cloudPolicy")
        if (
            material_policy in POLICY_ORDER
            and governance_policy in POLICY_ORDER
            and POLICY_ORDER[material_policy] > POLICY_ORDER[governance_policy]
        ):
            errors.append(f"materials.{material.get('id')}.cloudPolicy exceeds data governance")

    tasks = [item for item in document.get("tasks", []) if isinstance(item, dict)]
    execution = document.get("execution", {})
    if isinstance(execution.get("maxTasks"), int) and len(tasks) > execution["maxTasks"]:
        errors.append("tasks exceed execution.maxTasks")
    validate_dependencies(tasks, task_ids, errors)
    validate_model_selection(document, request_path, check_paths, task_ids, errors)

    allowed_prefixes = [item for item in execution.get("allowedCommandPrefixes", []) if isinstance(item, str)]
    gates = [item for item in document.get("qualityGates", []) if isinstance(item, dict)]
    for gate in gates:
        validate_gate(gate, allowed_prefixes, errors)
    if not any(gate.get("required") is True for gate in gates):
        errors.append("qualityGates must contain at least one required gate")

    mode = document.get("request", {}).get("requestedMode")
    approvals = document.get("approvals", {})
    autonomy = execution.get("autonomyLevel")
    if mode == "bounded-overnight":
        if document.get("job", {}).get("implementationPack", {}).get("status") != "selected":
            errors.append("bounded-overnight execution requires a selected implementation pack")
        for field in (
            "inputReviewed",
            "materialUsageApproved",
            "dataProcessingApproved",
            "qualityStrategyReviewed",
            "gateHarnessKnownBadDetected",
            "designDirectionApproved",
        ):
            if approvals.get(field) is not True:
                errors.append(f"approvals.{field} must be true for bounded-overnight execution")
        if document.get("dataGovernance", {}).get("localProcessingApproved") is not True:
            errors.append("dataGovernance.localProcessingApproved must be true for bounded-overnight execution")
        missing_stops = sorted(REQUIRED_OVERNIGHT_STOPS - set(document.get("stopConditions", [])))
        if missing_stops:
            errors.append(f"bounded-overnight execution is missing stop conditions: {', '.join(missing_stops)}")
        missing_actions = sorted(REQUIRED_PROHIBITED_ACTIONS - set(execution.get("prohibitedActions", [])))
        if missing_actions:
            errors.append(f"bounded-overnight execution is missing prohibited actions: {', '.join(missing_actions)}")

    if autonomy in {"isolated-write", "external-draft"}:
        if approvals.get("isolatedWritesApproved") is not True:
            errors.append("approvals.isolatedWritesApproved must be true for write autonomy")
        if not execution.get("allowedWritePaths"):
            errors.append("execution.allowedWritePaths must be non-empty for write autonomy")
        writable = [
            item for item in workspaces if item.get("role") in {"target", "output"} and item.get("access") == "isolated-write"
        ]
        if not writable:
            errors.append("write autonomy requires an isolated-write target or output workspace")
    if autonomy == "external-draft" and approvals.get("externalDraftApproved") is not True:
        errors.append("approvals.externalDraftApproved must be true for external-draft autonomy")

    if document.get("modelRouting", {}).get("cloudEnabled") is True:
        if approvals.get("cloudUseApproved") is not True:
            errors.append("approvals.cloudUseApproved must be true when cloud models are enabled")
        if governance_policy == "forbidden":
            errors.append("cloud models cannot be enabled when dataGovernance.cloudPolicy is forbidden")

    for decision in document.get("openDecisions", []):
        if not isinstance(decision, dict):
            continue
        decision_id = decision.get("id", "<unknown>")
        if decision.get("status") == "resolved" and not str(decision.get("resolution", "")).strip():
            errors.append(f"openDecisions.{decision_id}: resolved decisions require a resolution")
        if decision.get("status") == "non-blocking" and not str(decision.get("fallback", "")).strip():
            errors.append(f"openDecisions.{decision_id}: non-blocking decisions require a fallback")
        if decision.get("status") == "blocking":
            if mode == "bounded-overnight":
                errors.append(f"openDecisions.{decision_id}: blocking decisions must be resolved before overnight work")
            else:
                warnings.append(f"openDecisions.{decision_id} is blocking")


def validate_factory_job(path: Path, check_paths: bool = False) -> tuple[list[str], list[str]]:
    document = load_document(path)
    errors: list[str] = []
    warnings: list[str] = []
    validate_schema(document, errors)
    if not errors:
        validate_semantics(document, path, check_paths, errors, warnings)
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a technology-agnostic Factory job request")
    parser.add_argument("request", type=Path)
    parser.add_argument("--check-paths", action="store_true")
    args = parser.parse_args()
    try:
        errors, warnings = validate_factory_job(args.request, args.check_paths)
    except RequestContextError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print("Factory job request validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Factory job request is valid: {args.request}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

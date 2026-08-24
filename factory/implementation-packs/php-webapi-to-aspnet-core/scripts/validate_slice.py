#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


REQUIRED_FILES = (
    "slice.md",
    "legacy-analysis.md",
    "endpoint.md",
    "lld.md",
    "adr.md",
    "implementation-plan.md",
    "observability-plan.md",
    "design-review.json",
    "lessons.md",
    "learning-records.json",
    "scenarios.json",
    "quality-budget.json",
    "quality-results.json",
    "factory-metrics.json",
    "evidence/manifest.json",
)

REQUIRED_RECEIPTS = (
    "persistenceDiscovery",
    "legacyCharacterization",
    "knownBad",
    "targetTests",
    "architecture",
    "parity",
    "security",
    "performance",
)
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def load_json(path: Path, errors: list[str]) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"{path}: {error}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path}: expected a JSON object")
        return {}
    return value


def require_boolean(value: Any, label: str, errors: list[str]) -> None:
    if value is not True:
        errors.append(f"{label} must be true")


def require_boolean_value(value: Any, label: str, errors: list[str]) -> bool | None:
    if not isinstance(value, bool):
        errors.append(f"{label} must be a boolean")
        return None
    return value


def require_number(value: Any, label: str, errors: list[str]) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        errors.append(f"{label} must be numeric")
        return float("nan")
    return float(value)


def check_maximum(actual: Any, maximum: Any, label: str, errors: list[str]) -> None:
    actual_number = require_number(actual, label, errors)
    maximum_number = require_number(maximum, f"budget {label}", errors)
    if actual_number > maximum_number:
        errors.append(f"{label}={actual_number} exceeds maximum {maximum_number}")


def regression_percent(baseline: float, target: float) -> float:
    if baseline <= 0:
        return 0.0 if target <= baseline else float("inf")
    return ((target - baseline) / baseline) * 100.0


def validate_scenarios(path: Path, errors: list[str], complete: bool = False) -> None:
    catalog = load_json(path, errors)
    endpoint = catalog.get("endpoint")
    if not isinstance(endpoint, dict):
        errors.append("scenarios.json endpoint must be an object")
    else:
        if not isinstance(endpoint.get("method"), str) or not endpoint["method"].strip():
            errors.append("scenarios.json endpoint.method must be a non-empty string")
        route = endpoint.get("route")
        if not isinstance(route, str) or not route.startswith("/"):
            errors.append("scenarios.json endpoint.route must start with '/'")
    cases = catalog.get("cases")
    if not isinstance(cases, list) or not cases:
        errors.append("scenarios.json must contain cases")
        return
    identifiers = [case.get("id") for case in cases if isinstance(case, dict)]
    if len(identifiers) != len(set(identifiers)):
        errors.append("scenario IDs must be unique")
    kinds = {case.get("kind") for case in cases if isinstance(case, dict)}
    if "happy" not in kinds or "unhappy" not in kinds:
        errors.append("scenario catalog must contain happy and unhappy cases")
    alertable_signal_found = False
    method = str(endpoint.get("method", "")).upper() if isinstance(endpoint, dict) else ""
    mutating = method in {"POST", "PUT", "PATCH", "DELETE"}
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"scenarios.json cases[{index}] must be an object")
            continue
        for field in ("id", "kind", "inputDataRef"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                errors.append(f"scenarios.json cases[{index}].{field} must be a non-empty string")
        for field in ("request", "expectedHttp", "expectedDiagnostics"):
            if not isinstance(case.get(field), dict):
                errors.append(f"scenarios.json cases[{index}].{field} must be an object")
        if complete and isinstance(case.get("expectedHttp"), dict) and not case["expectedHttp"]:
            errors.append(f"scenarios.json cases[{index}].expectedHttp must define an expected result")
        diagnostics = case.get("expectedDiagnostics")
        if isinstance(diagnostics, dict):
            events = diagnostics.get("events")
            if not isinstance(events, list):
                errors.append(f"scenarios.json cases[{index}].expectedDiagnostics.events must be an array")
            else:
                for event_index, event in enumerate(events):
                    event_label = (
                        f"scenarios.json cases[{index}].expectedDiagnostics.events[{event_index}]"
                    )
                    if not isinstance(event, dict):
                        errors.append(f"{event_label} must be an object")
                        continue
                    if not isinstance(event.get("name"), str) or not event["name"].strip():
                        errors.append(f"{event_label}.name must be a non-empty string")
                    if event.get("minimumLevel") not in {
                        "Trace", "Debug", "Information", "Warning", "Error", "Critical"
                    }:
                        errors.append(f"{event_label}.minimumLevel is invalid")
                    for field in ("correlationRequired", "alertExpected", "forbiddenFieldsAbsent"):
                        if not isinstance(event.get(field), bool):
                            errors.append(f"{event_label}.{field} must be a boolean")
                    if event.get("alertExpected") is True and event.get("minimumLevel") in {
                        "Warning", "Error", "Critical"
                    }:
                        alertable_signal_found = True
        for field in ("databaseBefore", "databaseAfter", "cleanup"):
            if not isinstance(case.get(field), list):
                errors.append(f"scenarios.json cases[{index}].{field} must be an array")
        transition = case.get("stateTransition")
        if not isinstance(transition, dict):
            errors.append(f"scenarios.json cases[{index}].stateTransition must be an object")
        else:
            allowed_expectations = {"changed", "unchanged"} if mutating else {"read-only", "unchanged"}
            if complete and transition.get("expectation") not in allowed_expectations:
                errors.append(
                    f"scenarios.json cases[{index}].stateTransition.expectation must be one of "
                    + ", ".join(sorted(allowed_expectations))
                )
            for field in ("baselineRef", "legacyResultRef", "targetResultRef"):
                if not isinstance(transition.get(field), str) or not transition[field].strip():
                    errors.append(
                        f"scenarios.json cases[{index}].stateTransition.{field} must be a non-empty string"
                    )
            if not isinstance(transition.get("resetRequired"), bool):
                errors.append(
                    f"scenarios.json cases[{index}].stateTransition.resetRequired must be a boolean"
                )
            if not isinstance(transition.get("sideEffects"), list):
                errors.append(
                    f"scenarios.json cases[{index}].stateTransition.sideEffects must be an array"
                )
            if complete and mutating:
                if transition.get("resetRequired") is not True:
                    errors.append(
                        f"scenarios.json cases[{index}] mutating state transition requires resetRequired=true"
                    )
                for field in ("databaseBefore", "databaseAfter", "cleanup"):
                    if not case.get(field):
                        errors.append(
                            f"scenarios.json cases[{index}].{field} must contain explicit write-state assertions"
                        )
        parity_decision = case.get("parityDecision")
        if parity_decision not in {"match", "approved-delta"}:
            errors.append(
                f"scenarios.json cases[{index}].parityDecision must be match or approved-delta"
            )
        if parity_decision == "approved-delta" and not case.get("approvedDeltaId"):
            errors.append(
                f"scenarios.json cases[{index}].approvedDeltaId is required for an approved delta"
            )
    if complete and not alertable_signal_found:
        errors.append(
            "scenario catalog must define at least one alertable Warning/Error/Critical diagnostic event"
        )


def require_non_empty_list(value: Any, label: str, errors: list[str]) -> list[Any]:
    if not isinstance(value, list) or not value:
        errors.append(f"{label} must be a non-empty array")
        return []
    return value


def validate_deferred_capabilities(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list):
        errors.append("design-review.deferredCapabilities must be an array")
        return
    identifiers: list[str] = []
    for index, capability in enumerate(value):
        label = f"design-review.deferredCapabilities[{index}]"
        if not isinstance(capability, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in ("id", "capability", "reason", "owner", "targetStage", "reviewBy"):
            if not isinstance(capability.get(field), str) or not capability[field].strip():
                errors.append(f"{label}.{field} must be a non-empty string")
        identifiers.append(capability.get("id", ""))
        require_non_empty_list(capability.get("safeguards"), f"{label}.safeguards", errors)
        require_non_empty_list(capability.get("monitoring"), f"{label}.monitoring", errors)
        require_non_empty_list(
            capability.get("acceptanceCriteria"), f"{label}.acceptanceCriteria", errors
        )
        require_boolean(capability.get("approved"), f"{label}.approved", errors)
    if len(identifiers) != len(set(identifiers)):
        errors.append("deferred capability IDs must be unique")


def validate_delivery_handoffs(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list):
        errors.append("design-review.deliveryHandoffs must be an array")
        return
    identifiers: list[str] = []
    allowed_statuses = {"requested", "in-progress", "accepted", "blocked", "deferred"}
    for index, handoff in enumerate(value):
        label = f"design-review.deliveryHandoffs[{index}]"
        if not isinstance(handoff, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in (
            "id",
            "capability",
            "owner",
            "requestReference",
            "reviewBy",
        ):
            if not isinstance(handoff.get(field), str) or not handoff[field].strip():
                errors.append(f"{label}.{field} must be a non-empty string")
        identifiers.append(handoff.get("id", ""))
        if handoff.get("status") not in allowed_statuses:
            errors.append(f"{label}.status is invalid")
        require_non_empty_list(handoff.get("expectedEvidence"), f"{label}.expectedEvidence", errors)
        require_non_empty_list(
            handoff.get("acceptanceCriteria"), f"{label}.acceptanceCriteria", errors
        )
    if len(identifiers) != len(set(identifiers)):
        errors.append("delivery handoff IDs must be unique")


def validate_platform_selection(
    value: Any,
    delivery_handoffs: Any,
    errors: list[str],
) -> None:
    label = "design-review.platform"
    if not isinstance(value, dict):
        errors.append(f"{label} must be an object")
        return

    decision = value.get("decision")
    if decision not in {"not-selected", "external-handoff", "selected"}:
        errors.append(
            f"{label}.decision must be not-selected, external-handoff, or selected"
        )
    for field in ("owner", "reason"):
        if not isinstance(value.get(field), str) or not value[field].strip():
            errors.append(f"{label}.{field} must be a non-empty string")
    require_boolean(value.get("reviewed"), f"{label}.reviewed", errors)

    if decision == "selected":
        for field in ("selectedProfile", "selectedProfileVersion"):
            if not isinstance(value.get(field), str) or not value[field].strip():
                errors.append(f"{label}.{field} is required when a platform is selected")
        if value.get("profileFit") not in {"fit", "adapt"}:
            errors.append(f"{label}.profileFit must be fit or adapt when a platform is selected")

    if decision == "external-handoff" and (
        not isinstance(delivery_handoffs, list) or not delivery_handoffs
    ):
        errors.append(
            f"{label}.decision external-handoff requires at least one delivery handoff"
        )


def validate_design(slice_directory: Path, errors: list[str]) -> None:
    design_files = (
        "slice.md",
        "legacy-analysis.md",
        "endpoint.md",
        "lld.md",
        "adr.md",
        "implementation-plan.md",
        "observability-plan.md",
        "scenarios.json",
        "design-review.json",
    )
    for relative in design_files:
        if "TODO_REQUIRED" in (slice_directory / relative).read_text(encoding="utf-8"):
            errors.append(f"{relative} contains TODO_REQUIRED")

    review = load_json(slice_directory / "design-review.json", errors)
    if review.get("status") != "approved":
        errors.append("design-review.status must be approved")

    request_context = review.get("requestContext", {})
    for field in ("id", "revision"):
        if not isinstance(request_context.get(field), str) or not request_context[field].strip():
            errors.append(f"design-review.requestContext.{field} must be a non-empty string")
    if request_context.get("maximumPhase") not in {"implementation", "review-ready"}:
        errors.append(
            "design-review.requestContext.maximumPhase must authorize implementation or review-ready work"
        )

    legacy_analysis = review.get("legacyAnalysis", {})
    require_boolean(legacy_analysis.get("complete"), "design-review.legacyAnalysis.complete", errors)
    require_boolean(legacy_analysis.get("reviewed"), "design-review.legacyAnalysis.reviewed", errors)
    if not isinstance(legacy_analysis.get("evidenceRevision"), str) or not legacy_analysis[
        "evidenceRevision"
    ].strip():
        errors.append("design-review.legacyAnalysis.evidenceRevision must be a non-empty string")

    for section_name, fields in (
        (
            "contractDiscovery",
            ("versionedSourcesReviewed", "runtimeConfirmed", "differencesClassified", "reviewed"),
        ),
        (
            "persistenceDiscovery",
            (
                "databaseFirstSnapshotGenerated",
                "outputQuarantinedFromTarget",
                "providerAndCommandRecorded",
                "reviewed",
            ),
        ),
    ):
        section = review.get(section_name, {})
        for field in fields:
            require_boolean(section.get(field), f"design-review.{section_name}.{field}", errors)

    test_strategy = review.get("testStrategy", {})
    for field in ("legacyBaselineAccepted", "knownBadDetected", "reviewed"):
        require_boolean(test_strategy.get(field), f"design-review.testStrategy.{field}", errors)

    architecture = review.get("architecture", {})
    for field in ("decisionId", "selectedProfile", "selectedProfileVersion"):
        if not isinstance(architecture.get(field), str) or not architecture[field].strip():
            errors.append(f"design-review.architecture.{field} must be a non-empty string")
    if architecture.get("profileFit") not in {"fit", "adapt"}:
        errors.append("design-review.architecture.profileFit must be fit or adapt")
    require_non_empty_list(
        architecture.get("selectedComponents"),
        "design-review.architecture.selectedComponents",
        errors,
    )
    require_non_empty_list(
        architecture.get("rejectedAlternatives"),
        "design-review.architecture.rejectedAlternatives",
        errors,
    )
    require_boolean(architecture.get("reviewed"), "design-review.architecture.reviewed", errors)

    plan = review.get("implementationPlan", {})
    require_non_empty_list(plan.get("increments"), "design-review.implementationPlan.increments", errors)
    if not isinstance(plan.get("dependencies"), list):
        errors.append("design-review.implementationPlan.dependencies must be an array")
    require_non_empty_list(plan.get("risks"), "design-review.implementationPlan.risks", errors)
    require_boolean(plan.get("reviewed"), "design-review.implementationPlan.reviewed", errors)

    validate_deferred_capabilities(review.get("deferredCapabilities"), errors)
    delivery_handoffs = review.get("deliveryHandoffs")
    validate_delivery_handoffs(delivery_handoffs, errors)
    validate_platform_selection(review.get("platform"), delivery_handoffs, errors)

    observability = review.get("observability", {})
    levels = {"Trace", "Debug", "Information", "Warning", "Error", "Critical"}
    if observability.get("minimumProductionLevel") not in levels:
        errors.append("design-review.observability.minimumProductionLevel is invalid")
    if observability.get("diagnosticLevel") not in {"Trace", "Debug"}:
        errors.append("design-review.observability.diagnosticLevel must be Trace or Debug")
    for field in (
        "diagnosticLevelIsTimeBound",
        "auditTrailDefined",
        "automaticLevelRestorationDefined",
        "structuredEventsDefined",
        "correlationDefined",
        "redactionDefined",
        "unexpectedBehaviorSignalsDefined",
        "alertOwnershipDefined",
        "reviewed",
    ):
        require_boolean(observability.get(field), f"design-review.observability.{field}", errors)
    duration = require_number(
        observability.get("maximumDiagnosticDurationMinutes"),
        "design-review.observability.maximumDiagnosticDurationMinutes",
        errors,
    )
    if not 0 < duration <= 1440:
        errors.append("diagnostic verbosity duration must be between 1 and 1440 minutes")
    if not isinstance(observability.get("activationMechanism"), str) or not observability[
        "activationMechanism"
    ].strip():
        errors.append("design-review.observability.activationMechanism must be a non-empty string")

    approval = review.get("approval", {})
    require_boolean(
        approval.get("approvedForImplementation"),
        "design-review.approval.approvedForImplementation",
        errors,
    )
    for field in ("reviewer", "approvedAt"):
        if not isinstance(approval.get(field), str) or not approval[field].strip():
            errors.append(f"design-review.approval.{field} must be a non-empty string")


def validate_quality(slice_directory: Path, errors: list[str]) -> None:
    budget = load_json(slice_directory / "quality-budget.json", errors)
    results = load_json(slice_directory / "quality-results.json", errors)

    for field in ("strictReleaseBuildPassed", "architectureValidationPassed", "testsPassed"):
        require_boolean(results.get(field), f"quality-results.{field}", errors)

    coverage_budget = budget.get("coverage", {})
    coverage = results.get("coverage", {})
    line_rate = require_number(coverage.get("lineRate"), "coverage.lineRate", errors)
    branch_rate = require_number(coverage.get("branchRate"), "coverage.branchRate", errors)
    minimum_line_rate = require_number(
        coverage_budget.get("minimumLineRate"), "budget coverage.minimumLineRate", errors
    )
    minimum_branch_rate = require_number(
        coverage_budget.get("minimumBranchRate"), "budget coverage.minimumBranchRate", errors
    )
    if not 0 <= line_rate <= 1:
        errors.append("coverage.lineRate must be between 0 and 1")
    if not 0 <= branch_rate <= 1:
        errors.append("coverage.branchRate must be between 0 and 1")
    if line_rate < minimum_line_rate:
        errors.append("line coverage is below budget")
    if branch_rate < minimum_branch_rate:
        errors.append("branch coverage is below budget")

    check_maximum(
        results.get("parity", {}).get("unapprovedMismatches"),
        budget.get("parity", {}).get("maximumUnapprovedMismatches"),
        "parity.unapprovedMismatches",
        errors,
    )

    sonar_budget = budget.get("sonar", {})
    sonar = results.get("sonar", {})
    if sonar.get("qualityGate") != sonar_budget.get("requiredQualityGate"):
        errors.append("Sonar quality gate did not pass")
    for result_key, budget_key in (
        ("newBugs", "maximumNewBugs"),
        ("newVulnerabilities", "maximumNewVulnerabilities"),
        ("newBlockerIssues", "maximumNewBlockerIssues"),
        ("newCriticalIssues", "maximumNewCriticalIssues"),
        ("unreviewedSecurityHotspots", "maximumUnreviewedSecurityHotspots"),
    ):
        check_maximum(sonar.get(result_key), sonar_budget.get(budget_key), f"sonar.{result_key}", errors)

    security_budget = budget.get("security", {})
    security = results.get("security", {})
    for result_key, budget_key in (
        ("detectedSecrets", "maximumDetectedSecrets"),
        ("highVulnerabilities", "maximumHighVulnerabilities"),
        ("criticalVulnerabilities", "maximumCriticalVulnerabilities"),
    ):
        check_maximum(
            security.get(result_key), security_budget.get(budget_key), f"security.{result_key}", errors
        )

    performance_budget = budget.get("performance", {})
    performance = results.get("performance", {})
    samples = require_number(performance.get("samples"), "performance.samples", errors)
    minimum_samples = require_number(
        performance_budget.get("minimumSamples"), "budget performance.minimumSamples", errors
    )
    if samples < minimum_samples:
        errors.append("performance sample count is below budget")
    baseline_p95 = require_number(
        performance.get("baselineP95Milliseconds"), "performance.baselineP95Milliseconds", errors
    )
    target_p95 = require_number(
        performance.get("targetP95Milliseconds"), "performance.targetP95Milliseconds", errors
    )
    maximum_latency_regression = require_number(
        performance_budget.get("maximumP95LatencyRegressionPercent"),
        "budget performance.maximumP95LatencyRegressionPercent",
        errors,
    )
    if regression_percent(baseline_p95, target_p95) > maximum_latency_regression:
        errors.append("p95 latency regression exceeds budget")
    baseline_allocated = require_number(
        performance.get("baselineAllocatedBytes"), "performance.baselineAllocatedBytes", errors
    )
    target_allocated = require_number(
        performance.get("targetAllocatedBytes"), "performance.targetAllocatedBytes", errors
    )
    maximum_allocation_regression = require_number(
        performance_budget.get("maximumAllocatedBytesRegressionPercent"),
        "budget performance.maximumAllocatedBytesRegressionPercent",
        errors,
    )
    if regression_percent(baseline_allocated, target_allocated) > maximum_allocation_regression:
        errors.append("allocated-bytes regression exceeds budget")


def validate_evidence_artifacts(
    slice_directory: Path, manifest: dict[str, Any], errors: list[str]
) -> None:
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        errors.append("evidence.artifacts must be a non-empty object")
        return
    for name, value in artifacts.items():
        if not isinstance(value, str) or not value.strip():
            errors.append(f"evidence.artifacts.{name} must be a non-empty relative path")
            continue
        artifact = Path(value)
        if artifact.is_absolute():
            errors.append(f"evidence.artifacts.{name} must be relative to the slice")
            continue
        resolved = (slice_directory / artifact).resolve()
        if slice_directory not in resolved.parents and resolved != slice_directory:
            errors.append(f"evidence.artifacts.{name} escapes the slice directory")
        elif not resolved.is_file():
            errors.append(f"evidence artifact does not exist: {value}")


def canonical_receipt_hash(receipt: dict[str, Any]) -> str:
    unsigned = {key: value for key, value in receipt.items() if key != "receiptSha256"}
    encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_receipts(slice_directory: Path, manifest: dict[str, Any], errors: list[str]) -> None:
    receipts = manifest.get("receipts")
    if not isinstance(receipts, dict):
        errors.append("evidence.receipts must be an object")
        return
    for name in REQUIRED_RECEIPTS:
        relative = receipts.get(name)
        label = f"evidence.receipts.{name}"
        if not isinstance(relative, str) or not relative.strip():
            errors.append(f"{label} must be a non-empty relative path")
            continue
        path = Path(relative)
        resolved = (slice_directory / path).resolve()
        if path.is_absolute() or (
            slice_directory not in resolved.parents and resolved != slice_directory
        ):
            errors.append(f"{label} must remain inside the slice")
            continue
        receipt = load_json(resolved, errors)
        if not receipt:
            continue
        if receipt.get("name") != name:
            errors.append(f"{label} receipt name must be {name}")
        expected_stage = {
            "persistenceDiscovery": "persistence-discovery",
            "legacyCharacterization": "legacy-characterization",
            "knownBad": "known-bad",
            "parity": "parity",
        }.get(name)
        if expected_stage is not None and receipt.get("stage") != expected_stage:
            errors.append(f"{label} must come from Factory run-stage {expected_stage}")
        parsed = receipt.get("parsedResult")
        if name == "legacyCharacterization":
            if not isinstance(parsed, dict) or any(
                not isinstance(parsed.get(field), int) or isinstance(parsed[field], bool) or parsed[field] < 1
                for field in ("scenarioCount", "happyCount", "unhappyCount")
            ):
                errors.append(f"{label} must contain parsed positive characterization counts")
        elif name == "knownBad":
            if not isinstance(parsed, dict) or parsed.get("knownBadDetected") is not True:
                errors.append(f"{label} must contain parsed knownBadDetected=true")
        elif name == "parity":
            if not isinstance(parsed, dict):
                errors.append(f"{label} must contain a parsed parity result")
            else:
                case_count = parsed.get("caseCount")
                exact = parsed.get("exactMatches")
                approved = parsed.get("approvedDeltas")
                if (
                    not isinstance(case_count, int)
                    or isinstance(case_count, bool)
                    or case_count < 1
                    or not isinstance(exact, int)
                    or isinstance(exact, bool)
                    or not isinstance(approved, int)
                    or isinstance(approved, bool)
                    or exact + approved != case_count
                ):
                    errors.append(f"{label} must classify every executed case")
                for field in (
                    "unapprovedHttpMismatches",
                    "unapprovedDatabaseMismatches",
                    "unapprovedSideEffectMismatches",
                    "fixtureRestoreFailures",
                ):
                    if parsed.get(field) != 0:
                        errors.append(f"{label}.parsedResult.{field} must be zero")
        command = receipt.get("command")
        if not isinstance(command, list) or not command or not all(
            isinstance(part, str) and part for part in command
        ):
            errors.append(f"{label} command must be a non-empty string array")
        if receipt.get("exitCode") != 0:
            errors.append(f"{label} command did not exit successfully")
        for field in ("startedAt", "completedAt"):
            if not isinstance(receipt.get(field), str) or not receipt[field].strip():
                errors.append(f"{label}.{field} must be a non-empty timestamp")
        for identity in ("pack", "profile"):
            value = receipt.get(identity)
            if not isinstance(value, dict) or not value.get("id") or not value.get("version"):
                errors.append(f"{label}.{identity} must identify an id and version")
        output = receipt.get("output")
        if not isinstance(output, dict) or not SHA256.fullmatch(str(output.get("sha256", ""))):
            errors.append(f"{label}.output must contain a SHA-256 hash")
        else:
            output_path = output.get("path")
            if not isinstance(output_path, str):
                errors.append(f"{label}.output.path must be a relative path")
            else:
                raw_log = Path(output_path)
                log = (slice_directory / raw_log).resolve()
                if raw_log.is_absolute() or (
                    slice_directory not in log.parents and log != slice_directory
                ):
                    errors.append(f"{label}.output.path must remain inside the slice")
                elif not log.is_file():
                    errors.append(f"{label} output log does not exist: {output_path}")
                elif hashlib.sha256(log.read_bytes()).hexdigest() != output["sha256"]:
                    errors.append(f"{label} output log hash does not match the receipt")
        expected_hash = canonical_receipt_hash(receipt)
        if receipt.get("receiptSha256") != expected_hash:
            errors.append(f"{label} receipt hash is invalid")
        artifacts = receipt.get("artifacts")
        if not isinstance(artifacts, dict):
            errors.append(f"{label}.artifacts must be an object")
        else:
            for artifact_path, expected in artifacts.items():
                if not isinstance(artifact_path, str):
                    errors.append(f"{label} artifact paths must be strings")
                    continue
                raw_artifact = Path(artifact_path)
                artifact = (slice_directory / raw_artifact).resolve()
                if raw_artifact.is_absolute() or (
                    slice_directory not in artifact.parents and artifact != slice_directory
                ):
                    errors.append(f"{label} hashed artifact must remain inside the slice: {artifact_path}")
                elif not artifact.is_file():
                    errors.append(f"{label} hashed artifact does not exist: {artifact_path}")
                elif not SHA256.fullmatch(str(expected)):
                    errors.append(f"{label} artifact hash is invalid: {artifact_path}")
                elif hashlib.sha256(artifact.read_bytes()).hexdigest() != expected:
                    errors.append(f"{label} artifact hash does not match: {artifact_path}")


def calculated_gain(metrics: dict[str, Any]) -> dict[str, Any] | None:
    baseline = metrics.get("comparisonBaseline")
    actual = metrics.get("deliveryOutcome")
    if not isinstance(baseline, dict) or not isinstance(actual, dict):
        return None
    if baseline.get("status") != "comparable":
        return None

    def gain_percent(saved: float, baseline_value: float) -> float | None:
        return None if baseline_value <= 0 else round((saved / baseline_value) * 100.0, 2)

    elapsed_saved = baseline["elapsedMinutes"] - actual["elapsedMinutes"]
    human_saved = baseline["humanEffortMinutes"] - actual["humanEffortMinutes"]
    rework_saved = baseline["reworkMinutes"] - actual["reworkMinutes"]
    return {
        "calculationVersion": 1,
        "status": "computed",
        "reason": None,
        "elapsedMinutesSaved": elapsed_saved,
        "elapsedGainPercent": gain_percent(elapsed_saved, baseline["elapsedMinutes"]),
        "humanEffortMinutesSaved": human_saved,
        "humanEffortGainPercent": gain_percent(human_saved, baseline["humanEffortMinutes"]),
        "reworkMinutesSaved": rework_saved,
        "escapedDefectsReduction": baseline["escapedDefects"] - metrics["escapedDefects"],
    }


def validate_non_negative_fields(
    value: Any, label: str, fields: tuple[str, ...], errors: list[str]
) -> None:
    if not isinstance(value, dict):
        errors.append(f"{label} must be an object")
        return
    for field in fields:
        number = require_number(value.get(field), f"{label}.{field}", errors)
        if number < 0:
            errors.append(f"{label}.{field} must not be negative")


def validate_learning_records(
    slice_directory: Path, metrics: dict[str, Any], errors: list[str]
) -> None:
    document = load_json(slice_directory / "learning-records.json", errors)
    schema = load_json(
        Path(__file__).resolve().parents[1] / "schemas/learning-records.schema.json", errors
    )
    if schema:
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        for error in sorted(validator.iter_errors(document), key=lambda item: list(item.path)):
            location = ".".join(str(part) for part in error.path) or "root"
            errors.append(f"learning-records.{location}: {error.message}")

    if document.get("sliceId") != metrics.get("sliceId"):
        errors.append("learning-records.sliceId must match factory-metrics.sliceId")
    closure = document.get("closure")
    if isinstance(closure, dict) and closure.get("reviewed") is not True:
        errors.append("learning-records.closure.reviewed must be true")
    records = document.get("records")
    if isinstance(records, list):
        identifiers = [item.get("id") for item in records if isinstance(item, dict)]
        if len(identifiers) != len(set(identifiers)):
            errors.append("learning record IDs must be unique")
        if records and isinstance(closure, dict) and closure.get("noConfirmedLessonsReason") is not None:
            errors.append(
                "learning-records.closure.noConfirmedLessonsReason must be null when records exist"
            )
        if not records and isinstance(closure, dict):
            reason = closure.get("noConfirmedLessonsReason")
            if not isinstance(reason, str) or not reason.strip():
                errors.append(
                    "learning-records.closure.noConfirmedLessonsReason is required when no lessons exist"
                )
        if metrics.get("mismatchesFound", 0) > 0 and not records:
            errors.append("mismatchesFound requires at least one reviewed learning record")


def validate_factory_metrics(slice_directory: Path, errors: list[str]) -> dict[str, Any]:
    metrics = load_json(slice_directory / "factory-metrics.json", errors)
    if metrics.get("schemaVersion") != 3:
        errors.append("factory-metrics.schemaVersion must be 3")
    design_review = load_json(slice_directory / "design-review.json", errors)
    expected_request = design_review.get("requestContext", {})
    request_context = metrics.get("requestContext")
    if not isinstance(request_context, dict):
        errors.append("factory-metrics.requestContext must be an object")
    elif any(
        request_context.get(field) != expected_request.get(field)
        for field in ("id", "revision")
    ):
        errors.append("factory-metrics.requestContext must match design-review.requestContext")
    if metrics.get("profileDecision") not in {"fit", "adapt", "reject"}:
        errors.append("factory-metrics.profileDecision must be fit, adapt, or reject")
    durations = metrics.get("durationMinutes")
    if not isinstance(durations, dict):
        errors.append("factory-metrics.durationMinutes must be an object")
    else:
        for name in ("discovery", "design", "implementation", "parityRepair"):
            value = require_number(durations.get(name), f"factory-metrics.durationMinutes.{name}", errors)
            if value < 0:
                errors.append(f"factory-metrics.durationMinutes.{name} must not be negative")
    for name in (
        "mismatchesFound",
        "manualInterventions",
        "rulesOverridden",
        "validatorFalsePositives",
        "escapedDefects",
    ):
        value = require_number(metrics.get(name), f"factory-metrics.{name}", errors)
        if value < 0 or not value.is_integer():
            errors.append(f"factory-metrics.{name} must be a non-negative integer")

    validate_non_negative_fields(
        metrics.get("deliveryOutcome"),
        "factory-metrics.deliveryOutcome",
        ("elapsedMinutes", "humanEffortMinutes", "reworkMinutes", "defectsDetectedBeforeRelease"),
        errors,
    )
    baseline = metrics.get("comparisonBaseline")
    if not isinstance(baseline, dict):
        errors.append("factory-metrics.comparisonBaseline must be an object")
    else:
        status = baseline.get("status")
        if status not in {"comparable", "not-available"}:
            errors.append(
                "factory-metrics.comparisonBaseline.status must be comparable or not-available"
            )
        allowed_methods = {"manual-comparable", "historical-factory", "time-study", "not-available"}
        if baseline.get("method") not in allowed_methods:
            errors.append("factory-metrics.comparisonBaseline.method is invalid")
        for field in ("reference", "comparableScope"):
            if not isinstance(baseline.get(field), str) or not baseline[field].strip():
                errors.append(f"factory-metrics.comparisonBaseline.{field} must be non-empty")
        if status == "not-available":
            if baseline.get("method") != "not-available":
                errors.append(
                    "factory-metrics.comparisonBaseline.method must be not-available when no baseline exists"
                )
            if not isinstance(baseline.get("reason"), str) or not baseline["reason"].strip():
                errors.append(
                    "factory-metrics.comparisonBaseline.reason is required when no baseline exists"
                )
            for field in ("elapsedMinutes", "humanEffortMinutes", "reworkMinutes", "escapedDefects"):
                if baseline.get(field) is not None:
                    errors.append(
                        f"factory-metrics.comparisonBaseline.{field} must be null when no baseline exists"
                    )
        elif status == "comparable":
            if baseline.get("method") == "not-available":
                errors.append(
                    "factory-metrics.comparisonBaseline.method must identify the baseline method"
                )
            validate_non_negative_fields(
                baseline,
                "factory-metrics.comparisonBaseline",
                ("elapsedMinutes", "humanEffortMinutes", "reworkMinutes", "escapedDefects"),
                errors,
            )

    gain = metrics.get("gain")
    if not isinstance(gain, dict):
        errors.append("factory-metrics.gain must be an object")
    elif isinstance(baseline, dict) and baseline.get("status") == "not-available":
        if gain.get("calculationVersion") != 1 or gain.get("status") != "not-computable":
            errors.append("factory-metrics.gain must be not-computable without a baseline")
        if not isinstance(gain.get("reason"), str) or not gain["reason"].strip():
            errors.append("factory-metrics.gain.reason is required without a baseline")
        for field in (
            "elapsedMinutesSaved", "elapsedGainPercent", "humanEffortMinutesSaved",
            "humanEffortGainPercent", "reworkMinutesSaved", "escapedDefectsReduction",
        ):
            if gain.get(field) is not None:
                errors.append(f"factory-metrics.gain.{field} must be null without a baseline")
    elif isinstance(baseline, dict) and baseline.get("status") == "comparable":
        actual = metrics.get("deliveryOutcome")
        numeric_fields = ("elapsedMinutes", "humanEffortMinutes", "reworkMinutes")
        values_are_numeric = isinstance(actual, dict) and all(
            isinstance(container.get(field), (int, float))
            and not isinstance(container.get(field), bool)
            for container in (baseline, actual)
            for field in numeric_fields
        ) and isinstance(baseline.get("escapedDefects"), (int, float))
        expected = calculated_gain(metrics) if values_are_numeric else None
        if expected is not None and gain != expected:
            errors.append(
                "factory-metrics.gain does not match measured baseline/outcome; run learning_report.py --update"
            )

    autonomous_run = metrics.get("autonomousRun")
    if not isinstance(autonomous_run, dict):
        errors.append("factory-metrics.autonomousRun must be an object")
        return
    elapsed = require_number(
        autonomous_run.get("elapsedMinutes"),
        "factory-metrics.autonomousRun.elapsedMinutes",
        errors,
    )
    if elapsed < 0:
        errors.append("factory-metrics.autonomousRun.elapsedMinutes must not be negative")
    for name in (
        "completedTasks",
        "failedTasks",
        "blockedTasks",
        "retries",
        "localWorkerInvocations",
        "cloudSupervisorInvocations",
        "cloudInputTokens",
        "cloudOutputTokens",
    ):
        value = require_number(
            autonomous_run.get(name), f"factory-metrics.autonomousRun.{name}", errors
        )
        if value < 0 or not value.is_integer():
            errors.append(
                f"factory-metrics.autonomousRun.{name} must be a non-negative integer"
            )
    cost = autonomous_run.get("cloudCost")
    if not isinstance(cost, dict):
        errors.append("factory-metrics.autonomousRun.cloudCost must be an object")
    else:
        currency = cost.get("currency")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            errors.append(
                "factory-metrics.autonomousRun.cloudCost.currency must be an ISO-style currency code"
            )
        amount = require_number(
            cost.get("amount"), "factory-metrics.autonomousRun.cloudCost.amount", errors
        )
        if amount < 0:
            errors.append("factory-metrics.autonomousRun.cloudCost.amount must not be negative")
    review_minutes = require_number(
        autonomous_run.get("humanReviewMinutes"),
        "factory-metrics.autonomousRun.humanReviewMinutes",
        errors,
    )
    if review_minutes < 0:
        errors.append("factory-metrics.autonomousRun.humanReviewMinutes must not be negative")
    if autonomous_run.get("stopReason") not in {
        "completed",
        "policy-stop",
        "budget-exhausted",
        "retry-limit",
        "operator-stop",
        "not-applicable",
    }:
        errors.append("factory-metrics.autonomousRun.stopReason is invalid")
    require_boolean_value(
        autonomous_run.get("firstPassAccepted"),
        "factory-metrics.autonomousRun.firstPassAccepted",
        errors,
    )
    return metrics


def validate_complete(slice_directory: Path, errors: list[str]) -> None:
    validate_design(slice_directory, errors)
    for path in slice_directory.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".json"}:
            if "TODO_REQUIRED" in path.read_text(encoding="utf-8"):
                errors.append(f"{path.relative_to(slice_directory)} contains TODO_REQUIRED")

    manifest = load_json(slice_directory / "evidence/manifest.json", errors)
    for field in ("sliceId", "sourceRevision", "targetRevision", "fixtureRevision"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            errors.append(f"evidence.{field} must be a non-empty string")
    design_review = load_json(slice_directory / "design-review.json", errors)
    if manifest.get("requestContext") != design_review.get("requestContext"):
        errors.append("evidence.requestContext must match design-review.requestContext")
    for field in (
        "knownBadDetected",
        "legacyBaselineAccepted",
        "linqPadRegressionPassed",
        "databaseStateMatched",
    ):
        require_boolean(manifest.get(field), f"evidence.{field}", errors)
    write_scenarios_present = require_boolean_value(
        manifest.get("writeScenariosPresent"), "evidence.writeScenariosPresent", errors
    )
    if write_scenarios_present is True:
        require_boolean(manifest.get("writeFixturesRestored"), "evidence.writeFixturesRestored", errors)
    if manifest.get("unapprovedMismatchCount") != 0:
        errors.append("evidence.unapprovedMismatchCount must be zero")
    validate_evidence_artifacts(slice_directory, manifest, errors)
    validate_receipts(slice_directory, manifest, errors)

    validate_quality(slice_directory, errors)
    metrics = validate_factory_metrics(slice_directory, errors)
    validate_learning_records(slice_directory, metrics, errors)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate migration slice artifacts and gates")
    parser.add_argument("slice_directory", type=Path)
    parser.add_argument("--phase", choices=("scaffold", "design", "complete"), default="complete")
    args = parser.parse_args()

    slice_directory = args.slice_directory.resolve()
    errors: list[str] = []
    for relative in REQUIRED_FILES:
        if not (slice_directory / relative).is_file():
            errors.append(f"missing required file: {relative}")

    if not errors:
        validate_scenarios(
            slice_directory / "scenarios.json", errors, complete=args.phase in {"design", "complete"}
        )
        if args.phase == "design":
            validate_design(slice_directory, errors)
        elif args.phase == "complete":
            validate_complete(slice_directory, errors)

    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"Slice validation failed: {len(errors)} error(s)")
        return 1
    print(f"Slice validation passed for phase '{args.phase}': {slice_directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

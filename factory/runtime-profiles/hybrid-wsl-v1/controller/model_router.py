#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker


class ModelRoutingError(ValueError):
    pass


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ModelRoutingError(f"Timestamp must include a timezone: {value}")
    return parsed.astimezone(timezone.utc)


def schema_path() -> Path:
    candidates = (
        Path(__file__).resolve().parents[3] / "schemas/model-catalog.schema.json",
        Path("/opt/playbook/factory/schemas/model-catalog.schema.json"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ModelRoutingError("Model catalog schema is unavailable")


def load_yaml(path: Path, label: str) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ModelRoutingError(f"Cannot load {label} {path}: {error}") from error
    if not isinstance(value, dict):
        raise ModelRoutingError(f"{label} must be a YAML or JSON object")
    return value


def load_catalog(path: Path) -> dict[str, Any]:
    catalog = load_yaml(path, "model catalog")
    schema = json.loads(schema_path().read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(catalog),
        key=lambda item: list(item.absolute_path),
    )
    if errors:
        rendered = "; ".join(
            f"{'.'.join(str(part) for part in error.absolute_path) or 'catalog'}: {error.message}"
            for error in errors
        )
        raise ModelRoutingError(f"Model catalog validation failed: {rendered}")

    model_ids = [item["id"] for item in catalog["models"]]
    if len(model_ids) != len(set(model_ids)):
        raise ModelRoutingError("Model catalog contains duplicate model IDs")
    known_models = set(model_ids)
    promotion_ids = [item["id"] for item in catalog["promotions"]]
    if len(promotion_ids) != len(set(promotion_ids)):
        raise ModelRoutingError("Model catalog contains duplicate promotion IDs")
    for promotion in catalog["promotions"]:
        unknown = set(promotion["modelRefs"]) - known_models
        if unknown:
            raise ModelRoutingError(
                f"Promotion {promotion['id']} references unknown models: {', '.join(sorted(unknown))}"
            )
        if parse_time(promotion["startsAt"]) >= parse_time(promotion["endsAt"]):
            raise ModelRoutingError(f"Promotion {promotion['id']} has an invalid time window")
    for model in catalog["models"]:
        if model["defaultReasoningEffort"] not in model["supportedReasoningEfforts"]:
            raise ModelRoutingError(
                f"Model {model['id']} default reasoning effort is not supported"
            )
    return catalog


def policy_for_task(request: dict[str, Any], task_id: str) -> dict[str, Any]:
    policy = request.get("modelRouting", {}).get("selectionPolicy")
    if not isinstance(policy, dict):
        raise ModelRoutingError("Request does not define modelRouting.selectionPolicy")
    resolved = dict(policy)
    resolved.pop("taskOverrides", None)
    for override in policy.get("taskOverrides", []):
        if isinstance(override, dict) and override.get("taskId") == task_id:
            if "preferredModelRef" in override and "preferredModelCondition" not in override:
                resolved.pop("preferredModelCondition", None)
            resolved.update({key: value for key, value in override.items() if key != "taskId"})
            break
    return resolved


def active_promotion(
    catalog: dict[str, Any], model_ref: str, at: datetime, handling: str
) -> tuple[float, str | None]:
    if handling == "ignore":
        return 1.0, None
    matches = []
    for promotion in catalog["promotions"]:
        if (
            model_ref in promotion["modelRefs"]
            and parse_time(promotion["startsAt"]) <= at < parse_time(promotion["endsAt"])
            and parse_time(promotion["verifiedAt"]) <= at
        ):
            matches.append(promotion)
    if not matches:
        return 1.0, None
    best = min(matches, key=lambda item: item["costMultiplier"])
    return float(best["costMultiplier"]), best["id"]


def required_promotion_is_active(
    catalog: dict[str, Any], promotion_ref: str, model_ref: str, at: datetime, handling: str
) -> bool:
    matches = [item for item in catalog["promotions"] if item["id"] == promotion_ref]
    if len(matches) != 1:
        raise ModelRoutingError(f"Preferred-model condition references unknown promotion: {promotion_ref}")
    promotion = matches[0]
    return (
        handling == "verified-active-only"
        and model_ref in promotion["modelRefs"]
        and parse_time(promotion["startsAt"]) <= at < parse_time(promotion["endsAt"])
        and parse_time(promotion["verifiedAt"]) <= at
    )


def select_model(
    catalog: dict[str, Any],
    policy: dict[str, Any],
    role: str,
    capabilities: set[str],
    at: datetime | None = None,
) -> dict[str, Any]:
    now = (at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    catalog_info = catalog["catalog"]
    observed = parse_time(catalog_info["observedAt"])
    valid_until = parse_time(catalog_info["validUntil"])
    max_age_hours = int(policy["catalogMaxAgeHours"])
    age_hours = (now - observed).total_seconds() / 3600
    pricing_fallback = policy["pricingFallback"]
    stale = now > valid_until or age_hours < 0 or age_hours > max_age_hours
    if stale and pricing_fallback == "stop":
        raise ModelRoutingError("Model catalog is stale or outside its validity window")

    preferred = policy.get("preferredModelRef")
    original_preferred = preferred
    excluded_models: set[str] = set()
    forced_mode: str | None = None
    preferred_condition = policy.get("preferredModelCondition")
    if isinstance(preferred_condition, dict) and preferred:
        condition_active = not stale and required_promotion_is_active(
            catalog,
            preferred_condition["promotionRef"],
            preferred,
            now,
            policy["promotionHandling"],
        )
        if not condition_active:
            on_inactive = preferred_condition["onInactive"]
            if on_inactive == "stop":
                raise ModelRoutingError("Required preferred-model promotion is not active")
            if on_inactive == "fallback":
                excluded_models.add(preferred)
            preferred = None
            forced_mode = "cost-optimized"
    allowed = set(policy.get("allowedFallbackModelRefs", []))
    if original_preferred and original_preferred not in excluded_models:
        allowed.add(original_preferred)
    restrict_models = bool(allowed)
    candidates = []
    requested_reasoning = policy.get("reasoningEffort")
    for model in catalog["models"]:
        if (
            not model["enabled"]
            or model["id"] in excluded_models
            or (restrict_models and model["id"] not in allowed)
        ):
            continue
        if role not in model["roles"] or not capabilities.issubset(set(model["capabilities"])):
            continue
        if requested_reasoning and requested_reasoning not in model["supportedReasoningEfforts"]:
            continue
        multiplier, promotion_id = (1.0, None)
        if not stale:
            multiplier, promotion_id = active_promotion(
                catalog, model["id"], now, policy["promotionHandling"]
            )
        effective_cost = round(float(model["baseCostWeight"]) * multiplier, 6)
        maximum = policy.get("maxCostWeightPerInvocation")
        if isinstance(maximum, (int, float)) and effective_cost > maximum:
            continue
        candidates.append(
            {
                **model,
                "effectiveCostWeight": effective_cost,
                "promotionRef": promotion_id,
            }
        )

    by_id = {item["id"]: item for item in candidates}
    mode = forced_mode or policy["mode"]
    if stale and pricing_fallback == "use-preferred-model" and forced_mode is None:
        mode = "pinned"
    if mode in {"pinned", "preferred-first"} and preferred in by_id:
        selected = by_id[preferred]
    elif mode == "pinned":
        raise ModelRoutingError("Pinned preferred model is unavailable or does not satisfy the task")
    elif not candidates:
        raise ModelRoutingError("No allowed model satisfies the requested role, capabilities, and cost limit")
    elif mode == "cost-optimized":
        selected = min(
            candidates,
            key=lambda item: (
                item["effectiveCostWeight"],
                -item["qualityTier"],
                0 if item["id"] == preferred else 1,
                item["id"],
            ),
        )
    elif mode == "quality-first":
        selected = min(
            candidates,
            key=lambda item: (
                -item["qualityTier"],
                item["effectiveCostWeight"],
                0 if item["id"] == preferred else 1,
                item["id"],
            ),
        )
    else:
        selected = min(
            candidates,
            key=lambda item: (
                item["effectiveCostWeight"],
                -item["qualityTier"],
                item["id"],
            ),
        )

    return {
        "modelRef": selected["id"],
        "provider": selected["provider"],
        "adapter": selected["adapter"],
        "model": selected["model"],
        "qualityTier": selected["qualityTier"],
        "reasoningEffort": requested_reasoning or selected["defaultReasoningEffort"],
        "effectiveCostWeight": selected["effectiveCostWeight"],
        "promotionRef": selected["promotionRef"],
        "catalogId": catalog_info["id"],
        "catalogObservedAt": catalog_info["observedAt"],
        "selectedAt": now.isoformat(),
        "selectionMode": mode,
        "requestedPreferredModelRef": original_preferred,
        "preferredModelCondition": preferred_condition,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Select a capable model from a verified Factory catalog")
    parser.add_argument("--catalog", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--task", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--capability", action="append", required=True)
    parser.add_argument("--at", help="UTC or offset timestamp used for reproducible routing")
    args = parser.parse_args()

    try:
        catalog = load_catalog(args.catalog)
        request = load_yaml(args.request, "factory request")
        policy = policy_for_task(request, args.task)
        selected = select_model(
            catalog,
            policy,
            args.role,
            set(args.capability),
            parse_time(args.at) if args.at else None,
        )
    except ModelRoutingError as error:
        print(f"ERROR: {error}")
        return 1
    print(json.dumps(selected, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

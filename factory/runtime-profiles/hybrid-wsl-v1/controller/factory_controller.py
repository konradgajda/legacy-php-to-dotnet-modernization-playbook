#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from validate_request_context import RequestContextError, validate_request_context
from validate_factory_job import validate_factory_job


MAX_BODY_BYTES = 1_048_576
RUN_ID = re.compile(r"^[a-z][a-z0-9-]{0,63}--[0-9a-f]{12}$")
TASK_OUTCOMES = {"succeeded", "failed", "blocked"}
STATE_LOCK = threading.RLock()
DEFAULT_LEASE_SECONDS = 300
MIN_LEASE_SECONDS = 30
MAX_LEASE_SECONDS = 3600


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(f"{path.suffix}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


class ControllerError(ValueError):
    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST) -> None:
        super().__init__(message)
        self.status = status


class RunStore:
    def __init__(self, input_root: Path, runs_root: Path) -> None:
        self.input_root = input_root.resolve()
        self.runs_root = runs_root.resolve()
        self.runs_root.mkdir(parents=True, exist_ok=True)
        self.database_path = self.runs_root / "controller.sqlite3"
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
                    event_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS idempotency_results (
                    scope TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    status_code INTEGER NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (scope, idempotency_key)
                );
                """
            )
        self.import_legacy_runs()

    def import_legacy_runs(self) -> None:
        for state_path in self.runs_root.glob("*/state.json"):
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
                run_id = state["runId"]
                self.run_directory(run_id)
            except (OSError, json.JSONDecodeError, KeyError, ControllerError):
                continue
            state["schemaVersion"] = max(int(state.get("schemaVersion", 1)), 2)
            state.setdefault("usage", {}).setdefault("reservedCloudAmount", 0.0)
            recovered_legacy_tasks = []
            for task in state.get("tasks", []):
                if task.get("status") == "running" and not task.get("leaseExpiresAt"):
                    task["status"] = "pending"
                    task["lastReason"] = "legacy running task imported without a lease"
                    recovered_legacy_tasks.append(task.get("id"))
            if recovered_legacy_tasks:
                state["status"] = "running"
                state["stopReason"] = None
            with self.connect() as connection:
                exists = connection.execute(
                    "SELECT 1 FROM runs WHERE run_id = ?", (run_id,)
                ).fetchone()
                if exists is not None:
                    continue
                connection.execute(
                    "INSERT INTO runs(run_id, state_json, updated_at) VALUES (?, ?, ?)",
                    (run_id, json.dumps(state, sort_keys=True), state["updatedAt"]),
                )
                audit_path = state_path.parent / "audit.jsonl"
                if audit_path.is_file():
                    for line in audit_path.read_text(encoding="utf-8").splitlines():
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        connection.execute(
                            "INSERT INTO audit_events(run_id, event_json) VALUES (?, ?)",
                            (run_id, json.dumps(event, sort_keys=True)),
                        )
                if recovered_legacy_tasks:
                    event = {
                        "at": utc_now(),
                        "runId": run_id,
                        "type": "legacy-tasks-recovered",
                        "details": {"taskIds": recovered_legacy_tasks},
                    }
                    connection.execute(
                        "INSERT INTO audit_events(run_id, event_json) VALUES (?, ?)",
                        (run_id, json.dumps(event, sort_keys=True)),
                    )

    def request_path(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ControllerError("requestPath must be a non-empty path relative to the intake root")
        candidate = (self.input_root / relative_path).resolve()
        if Path(relative_path).is_absolute() or not within(candidate, self.input_root):
            raise ControllerError("requestPath must remain inside the configured intake root")
        if not candidate.is_file():
            raise ControllerError("request context does not exist in the intake root")
        return candidate

    def run_directory(self, run_id: str) -> Path:
        if not RUN_ID.fullmatch(run_id):
            raise ControllerError("invalid run ID")
        directory = (self.runs_root / run_id).resolve()
        if not within(directory, self.runs_root):
            raise ControllerError("run path escapes the configured runs root")
        return directory

    def load(self, run_id: str) -> dict[str, Any]:
        self.run_directory(run_id)
        with self.connect() as connection:
            row = connection.execute(
                "SELECT state_json FROM runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        if row is None:
            raise ControllerError("run not found", HTTPStatus.NOT_FOUND)
        value = json.loads(row["state_json"])
        if not isinstance(value, dict):
            raise ControllerError("stored run state is invalid", HTTPStatus.INTERNAL_SERVER_ERROR)
        return value

    def save(
        self,
        state: dict[str, Any],
        event_type: str,
        details: dict[str, Any],
        idempotency: tuple[str, str, HTTPStatus, dict[str, Any]] | None = None,
    ) -> None:
        directory = self.run_directory(state["runId"])
        state["updatedAt"] = utc_now()
        event = {
            "at": state["updatedAt"],
            "runId": state["runId"],
            "type": event_type,
            "details": details,
        }
        state_json = json.dumps(state, sort_keys=True)
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO runs(run_id, state_json, updated_at) VALUES (?, ?, ?)
                   ON CONFLICT(run_id) DO UPDATE SET
                     state_json = excluded.state_json, updated_at = excluded.updated_at""",
                (state["runId"], state_json, state["updatedAt"]),
            )
            connection.execute(
                "INSERT INTO audit_events(run_id, event_json) VALUES (?, ?)",
                (state["runId"], json.dumps(event, sort_keys=True)),
            )
            if idempotency is not None:
                scope, key, status, response = idempotency
                connection.execute(
                    """INSERT INTO idempotency_results
                       (scope, idempotency_key, status_code, response_json, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (scope, key, int(status), json.dumps(response, sort_keys=True), utc_now()),
                )
        self.export_projections(state["runId"], state)

    def idempotent_result(self, scope: str, key: str) -> tuple[HTTPStatus, dict[str, Any]] | None:
        with self.connect() as connection:
            row = connection.execute(
                """SELECT status_code, response_json FROM idempotency_results
                   WHERE scope = ? AND idempotency_key = ?""",
                (scope, key),
            ).fetchone()
        if row is None:
            return None
        return HTTPStatus(row["status_code"]), json.loads(row["response_json"])

    def export_projections(self, run_id: str, state: dict[str, Any]) -> None:
        directory = self.run_directory(run_id)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT event_json FROM audit_events WHERE run_id = ? ORDER BY sequence", (run_id,)
            ).fetchall()
        atomic_json(directory / "state.json", state)
        audit_path = directory / "audit.jsonl"
        temporary = audit_path.with_suffix(f".jsonl.{uuid.uuid4().hex}.tmp")
        temporary.write_text("".join(f"{row['event_json']}\n" for row in rows), encoding="utf-8")
        os.replace(temporary, audit_path)
        report = morning_report(state)
        atomic_json(directory / "morning-report.json", report)
        report_path = directory / "morning-report.md"
        report_temporary = report_path.with_suffix(f".md.{uuid.uuid4().hex}.tmp")
        report_temporary.write_text(render_morning_report(report), encoding="utf-8")
        os.replace(report_temporary, report_path)

    def admit(self, relative_request_path: str) -> dict[str, Any]:
        request_path = self.request_path(relative_request_path)
        document = yaml.safe_load(request_path.read_text(encoding="utf-8"))
        is_generic_job = isinstance(document, dict) and isinstance(document.get("job"), dict)
        try:
            if is_generic_job:
                errors, warnings = validate_factory_job(request_path, check_paths=False)
            else:
                errors, warnings = validate_request_context(request_path, check_paths=False)
        except RequestContextError as error:
            raise ControllerError(str(error)) from error
        if errors:
            raise ControllerError("request context validation failed", HTTPStatus.UNPROCESSABLE_ENTITY)

        request_id = document["request"]["id"]
        request_hash = hashlib.sha256(canonical_json(document)).hexdigest()
        run_id = f"{request_id[:48]}--{uuid.uuid4().hex[:12]}"
        directory = self.run_directory(run_id)
        directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        shutil.copy2(request_path, directory / "request.yaml")

        cloud_enabled = (
            document["modelRouting"].get("cloudEnabled") is True
            if is_generic_job
            else document["modelRouting"]["cloudSupervisor"].get("enabled") is True
        )
        selection_policy = document["modelRouting"].get("selectionPolicy", {})
        task_model_overrides = {
            item["taskId"]: item
            for item in selection_policy.get("taskOverrides", [])
            if isinstance(item, dict) and isinstance(item.get("taskId"), str)
        }
        tasks = []
        for task in document["tasks"]:
            route = "model-router" if selection_policy else "local-worker"
            if not selection_policy and cloud_enabled and (
                task["risk"] == "high" or task["kind"] in {"design", "verify", "review"}
            ):
                route = "cloud-supervisor"
            model_request = None
            if selection_policy:
                override = task_model_overrides.get(task["id"], {})
                preferred_condition = selection_policy.get("preferredModelCondition")
                if "preferredModelRef" in override:
                    preferred_condition = override.get("preferredModelCondition")
                model_request = {
                    "mode": override.get("mode", selection_policy["mode"]),
                    "preferredModelRef": override.get(
                        "preferredModelRef", selection_policy.get("preferredModelRef")
                    ),
                    "allowedFallbackModelRefs": selection_policy.get(
                        "allowedFallbackModelRefs", []
                    ),
                    "catalogPath": selection_policy["catalogPath"],
                    "catalogMaxAgeHours": selection_policy["catalogMaxAgeHours"],
                    "promotionHandling": selection_policy["promotionHandling"],
                    "pricingFallback": selection_policy["pricingFallback"],
                    "maxCostWeightPerInvocation": override.get(
                        "maxCostWeightPerInvocation",
                        selection_policy.get("maxCostWeightPerInvocation"),
                    ),
                    "reasoningEffort": override.get(
                        "reasoningEffort", selection_policy.get("reasoningEffort")
                    ),
                    "preferredModelCondition": preferred_condition,
                }
            tasks.append(
                {
                    "id": task["id"],
                    "kind": task["kind"],
                    "risk": task["risk"],
                    "dependsOn": task["dependsOn"],
                    "maximumPhase": task.get("maximumPhase", "review-ready"),
                    "route": route,
                    "status": "pending",
                    "attempts": 0,
                    "lastReason": None,
                    "evidenceRefs": [],
                    "modelRequest": model_request,
                }
            )

        now = utc_now()
        state = {
            "schemaVersion": 2,
            "runId": run_id,
            "request": {
                "id": request_id,
                "createdAt": document["request"]["createdAt"],
                "sha256": request_hash,
                "maximumPhase": document["execution"].get("maximumPhase", "review-ready"),
                "jobType": document.get("job", {}).get("type", "modernization"),
            },
            "status": "admitted",
            "createdAt": now,
            "updatedAt": now,
            "budget": {
                "maxDurationMinutes": document["execution"]["maxDurationMinutes"],
                "maxRetriesPerTask": document["execution"]["maxRetriesPerTask"],
                "cloudCurrency": document["execution"]["cloudBudget"]["currency"],
                "maxCloudAmount": document["execution"]["cloudBudget"]["maxAmount"],
            },
            "usage": {
                "cloudAmount": 0.0,
                "reservedCloudAmount": 0.0,
                "cloudInputTokens": 0,
                "cloudOutputTokens": 0,
                "localInvocations": 0,
                "cloudInvocations": 0,
                "routedInvocations": 0,
                "byModel": {},
            },
            "continueIndependentTasksAfterFailure": document["execution"][
                "continueIndependentTasksAfterFailure"
            ],
            "tasks": tasks,
            "warnings": warnings,
            "stopReason": None,
        }
        self.save(state, "run-admitted", {"requestSha256": request_hash, "warnings": warnings})
        return state


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def task_map(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {task["id"]: task for task in state["tasks"]}


def validate_short_identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ControllerError(f"{name} must be a non-empty string no longer than 200 characters")
    return value.strip()


def available_cloud_amount(state: dict[str, Any]) -> float:
    return round(
        state["budget"]["maxCloudAmount"]
        - state["usage"]["cloudAmount"]
        - state["usage"].get("reservedCloudAmount", 0.0),
        6,
    )


def enforce_budget(state: dict[str, Any]) -> None:
    elapsed = (datetime.now(timezone.utc) - parse_time(state["createdAt"])).total_seconds() / 60
    if elapsed > state["budget"]["maxDurationMinutes"]:
        state["status"] = "stopped"
        state["stopReason"] = "budget-exhausted"
    if state["usage"]["cloudAmount"] > state["budget"]["maxCloudAmount"]:
        state["status"] = "stopped"
        state["stopReason"] = "budget-exhausted"


def clear_lease(task: dict[str, Any]) -> None:
    for name in ("attemptId", "workerId", "leasedAt", "leaseExpiresAt", "lastHeartbeatAt"):
        task.pop(name, None)


def recover_expired_tasks(
    state: dict[str, Any], now: datetime | None = None
) -> list[dict[str, Any]]:
    observed_at = now or datetime.now(timezone.utc)
    recovered = []
    for task in state["tasks"]:
        if task["status"] != "running" or not task.get("leaseExpiresAt"):
            continue
        if parse_time(task["leaseExpiresAt"]) > observed_at:
            continue
        released = round(float(task.pop("reservedCloudAmount", 0.0)), 6)
        state["usage"]["reservedCloudAmount"] = round(
            max(0.0, state["usage"].get("reservedCloudAmount", 0.0) - released), 6
        )
        attempt_id = task.get("attemptId")
        if task["attempts"] <= state["budget"]["maxRetriesPerTask"]:
            task["status"] = "pending"
            reason = "lease expired; task returned to pending"
        else:
            task["status"] = "failed"
            reason = "lease expired; retry limit reached"
        task["lastReason"] = reason
        clear_lease(task)
        recovered.append(
            {"taskId": task["id"], "attemptId": attempt_id, "status": task["status"], "reason": reason}
        )
    if recovered and state["status"] not in {"stopped", "completed"}:
        state["status"] = (
            "running"
            if any(task["status"] in {"pending", "running"} for task in state["tasks"])
            else "failed"
        )
    return recovered


def validate_lease_seconds(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ControllerError("leaseSeconds must be an integer")
    if not MIN_LEASE_SECONDS <= value <= MAX_LEASE_SECONDS:
        raise ControllerError(
            f"leaseSeconds must be between {MIN_LEASE_SECONDS} and {MAX_LEASE_SECONDS}"
        )
    return value


def estimated_cloud_reservation(task: dict[str, Any], value: Any) -> float:
    if value is None:
        return 0.0
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
        raise ControllerError("estimatedCloudAmount must be a non-negative number")
    amount = round(float(value), 6)
    if task["route"] in {"cloud-supervisor", "model-router"} and amount <= 0:
        raise ControllerError("cloud-routed tasks require a positive estimatedCloudAmount")
    return amount


def next_task(
    state: dict[str, Any],
    *,
    worker_id: str = "legacy-worker",
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
    estimated_cloud_amount: float | int | None = None,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    observed_at = now or datetime.now(timezone.utc)
    validate_short_identifier(worker_id, "workerId")
    validate_lease_seconds(lease_seconds)
    recover_expired_tasks(state, observed_at)
    enforce_budget(state)
    if state["status"] in {"completed", "stopped", "failed"}:
        return None
    by_id = task_map(state)
    for task in state["tasks"]:
        if task["status"] != "pending":
            continue
        dependencies = [by_id[item]["status"] for item in task["dependsOn"]]
        if any(status in {"failed", "blocked"} for status in dependencies):
            task["status"] = "blocked"
            task["lastReason"] = "dependency did not succeed"
            continue
        if all(status == "succeeded" for status in dependencies):
            reservation = estimated_cloud_reservation(task, estimated_cloud_amount)
            if reservation > available_cloud_amount(state):
                state["status"] = "stopped"
                state["stopReason"] = "cloud-budget-reservation-denied"
                return None
            task["status"] = "running"
            task["attempts"] += 1
            task["attemptId"] = uuid.uuid4().hex
            task["workerId"] = worker_id
            task["leasedAt"] = observed_at.isoformat()
            task["lastHeartbeatAt"] = observed_at.isoformat()
            task["leaseExpiresAt"] = (observed_at + timedelta(seconds=lease_seconds)).isoformat()
            task["reservedCloudAmount"] = reservation
            state["usage"]["reservedCloudAmount"] = round(
                state["usage"].get("reservedCloudAmount", 0.0) + reservation, 6
            )
            usage_key = {
                "cloud-supervisor": "cloudInvocations",
                "model-router": "routedInvocations",
            }.get(task["route"], "localInvocations")
            state["usage"][usage_key] += 1
            state["status"] = "running"
            return task

    statuses = {task["status"] for task in state["tasks"]}
    if statuses == {"succeeded"}:
        state["status"] = "completed"
        state["stopReason"] = "completed"
    elif not ({"pending", "running"} & statuses):
        state["status"] = "failed"
        state["stopReason"] = "retry-limit" if "failed" in statuses else "dependency-blocked"
    return None


def heartbeat_task(
    state: dict[str, Any], task_id: str, payload: dict[str, Any], now: datetime | None = None
) -> dict[str, Any]:
    task = task_map(state).get(task_id)
    if task is None:
        raise ControllerError("task not found", HTTPStatus.NOT_FOUND)
    if task["status"] != "running":
        raise ControllerError("only a running task can accept a heartbeat", HTTPStatus.CONFLICT)
    attempt_id = validate_short_identifier(payload.get("attemptId"), "attemptId")
    worker_id = validate_short_identifier(payload.get("workerId"), "workerId")
    if attempt_id != task.get("attemptId") or worker_id != task.get("workerId"):
        raise ControllerError("heartbeat does not match the active task lease", HTTPStatus.CONFLICT)
    observed_at = now or datetime.now(timezone.utc)
    if parse_time(task["leaseExpiresAt"]) <= observed_at:
        raise ControllerError("task lease has expired", HTTPStatus.CONFLICT)
    lease_seconds = validate_lease_seconds(payload.get("leaseSeconds", DEFAULT_LEASE_SECONDS))
    task["lastHeartbeatAt"] = observed_at.isoformat()
    task["leaseExpiresAt"] = (observed_at + timedelta(seconds=lease_seconds)).isoformat()
    return task


def record_result(state: dict[str, Any], task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    task = task_map(state).get(task_id)
    if task is None:
        raise ControllerError("task not found", HTTPStatus.NOT_FOUND)
    if task["status"] != "running":
        raise ControllerError("only a running task can accept a result", HTTPStatus.CONFLICT)
    supplied_attempt_id = payload.get("attemptId")
    if supplied_attempt_id is not None and supplied_attempt_id != task.get("attemptId"):
        raise ControllerError("result does not match the active task attempt", HTTPStatus.CONFLICT)
    outcome = payload.get("outcome")
    if outcome not in TASK_OUTCOMES:
        raise ControllerError("outcome must be succeeded, failed, or blocked")
    reason = payload.get("reason")
    if reason is not None and (not isinstance(reason, str) or len(reason) > 2000):
        raise ControllerError("reason must be a string no longer than 2000 characters")
    evidence = payload.get("evidenceRefs", [])
    if not isinstance(evidence, list) or any(not isinstance(item, str) for item in evidence):
        raise ControllerError("evidenceRefs must be an array of strings")

    for name in ("cloudInputTokens", "cloudOutputTokens"):
        value = payload.get(name, 0)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ControllerError(f"{name} must be a non-negative integer")
        state["usage"][name] += value
    cloud_amount = payload.get("cloudAmount")
    if cloud_amount is None and isinstance(payload.get("modelUsage"), dict):
        cloud_amount = payload["modelUsage"].get("billedAmount", 0)
    if cloud_amount is None:
        cloud_amount = 0
    if not isinstance(cloud_amount, (int, float)) or isinstance(cloud_amount, bool) or cloud_amount < 0:
        raise ControllerError("cloudAmount must be a non-negative number")

    model_usage = payload.get("modelUsage")
    if model_usage is not None:
        if not isinstance(model_usage, dict):
            raise ControllerError("modelUsage must be an object")
        for name in ("modelRef", "provider", "adapter", "catalogId", "catalogObservedAt"):
            value = model_usage.get(name)
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ControllerError(f"modelUsage.{name} must be a non-empty short string")
        for name in ("inputTokens", "outputTokens"):
            value = model_usage.get(name, 0)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ControllerError(f"modelUsage.{name} must be a non-negative integer")
        billed_amount = model_usage.get("billedAmount", 0)
        if (
            not isinstance(billed_amount, (int, float))
            or isinstance(billed_amount, bool)
            or billed_amount < 0
        ):
            raise ControllerError("modelUsage.billedAmount must be a non-negative number")
        if "cloudAmount" in payload and round(float(cloud_amount), 6) != round(
            float(billed_amount), 6
        ):
            raise ControllerError("cloudAmount must match modelUsage.billedAmount")
        promotion_ref = model_usage.get("promotionRef")
        if promotion_ref is not None and (
            not isinstance(promotion_ref, str) or len(promotion_ref) > 200
        ):
            raise ControllerError("modelUsage.promotionRef must be a short string or null")
        normalized_usage = {
            "modelRef": model_usage["modelRef"],
            "provider": model_usage["provider"],
            "adapter": model_usage["adapter"],
            "catalogId": model_usage["catalogId"],
            "catalogObservedAt": model_usage["catalogObservedAt"],
            "promotionRef": promotion_ref,
            "inputTokens": model_usage.get("inputTokens", 0),
            "outputTokens": model_usage.get("outputTokens", 0),
            "billedAmount": round(float(billed_amount), 6),
        }
        task.setdefault("modelUsage", []).append(normalized_usage)
        by_model = state["usage"].setdefault("byModel", {})
        aggregate = by_model.setdefault(
            normalized_usage["modelRef"],
            {"invocations": 0, "inputTokens": 0, "outputTokens": 0, "billedAmount": 0.0},
        )
        aggregate["invocations"] += 1
        aggregate["inputTokens"] += normalized_usage["inputTokens"]
        aggregate["outputTokens"] += normalized_usage["outputTokens"]
        aggregate["billedAmount"] = round(
            aggregate["billedAmount"] + normalized_usage["billedAmount"], 6
        )

    state["usage"]["cloudAmount"] = round(
        state["usage"]["cloudAmount"] + float(cloud_amount), 6
    )
    reservation = round(float(task.pop("reservedCloudAmount", 0.0)), 6)
    state["usage"]["reservedCloudAmount"] = round(
        max(0.0, state["usage"].get("reservedCloudAmount", 0.0) - reservation), 6
    )
    task["lastReason"] = reason
    task["evidenceRefs"] = evidence
    clear_lease(task)
    if outcome == "failed" and task["attempts"] <= state["budget"]["maxRetriesPerTask"]:
        task["status"] = "pending"
    else:
        task["status"] = outcome
    enforce_budget(state)
    if outcome == "failed" and not state["continueIndependentTasksAfterFailure"]:
        state["status"] = "stopped"
        state["stopReason"] = "retry-limit"
    return task


def morning_report(state: dict[str, Any]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    attention = []
    active = []
    observed_at = datetime.now(timezone.utc)
    for task in state["tasks"]:
        counts[task["status"]] = counts.get(task["status"], 0) + 1
        if task["status"] == "running":
            active.append(
                {
                    "taskId": task["id"],
                    "workerId": task.get("workerId"),
                    "attemptId": task.get("attemptId"),
                    "leaseExpiresAt": task.get("leaseExpiresAt"),
                }
            )
            if task.get("leaseExpiresAt") and parse_time(task["leaseExpiresAt"]) <= observed_at:
                attention.append(
                    {
                        "taskId": task["id"],
                        "status": "lease-expired",
                        "reason": "worker heartbeat is overdue; dispatch polling will recover it",
                    }
                )
        if task["status"] in {"failed", "blocked"}:
            attention.append(
                {"taskId": task["id"], "status": task["status"], "reason": task.get("lastReason")}
            )
    spent = round(float(state["usage"]["cloudAmount"]), 6)
    reserved = round(float(state["usage"].get("reservedCloudAmount", 0.0)), 6)
    maximum = round(float(state["budget"]["maxCloudAmount"]), 6)
    return {
        "schemaVersion": 1,
        "generatedAt": utc_now(),
        "runId": state["runId"],
        "runStatus": state["status"],
        "stopReason": state.get("stopReason"),
        "taskCounts": counts,
        "activeLeases": active,
        "requiresAttention": attention,
        "cloudBudget": {
            "currency": state["budget"]["cloudCurrency"],
            "maximum": maximum,
            "spent": spent,
            "reserved": reserved,
            "available": round(maximum - spent - reserved, 6),
        },
    }


def render_morning_report(report: dict[str, Any]) -> str:
    counts = ", ".join(
        f"{status}: {count}" for status, count in sorted(report["taskCounts"].items())
    ) or "none"
    budget = report["cloudBudget"]
    lines = [
        f"# Factory morning report: {report['runId']}",
        "",
        f"Generated: {report['generatedAt']}",
        f"Status: {report['runStatus']}",
        f"Stop reason: {report['stopReason'] or 'none'}",
        f"Tasks: {counts}",
        (
            f"Cloud budget ({budget['currency']}): spent {budget['spent']}, "
            f"reserved {budget['reserved']}, available {budget['available']} "
            f"of {budget['maximum']}"
        ),
        "",
        "## Active leases",
        "",
    ]
    if report["activeLeases"]:
        lines.extend(
            f"- {item['taskId']} — {item['workerId']} — expires {item['leaseExpiresAt']}"
            for item in report["activeLeases"]
        )
    else:
        lines.append("- None")
    lines.extend(["", "## Requires attention", ""])
    if report["requiresAttention"]:
        lines.extend(
            f"- {item['taskId']} — {item['status']}: {item['reason'] or 'no reason supplied'}"
            for item in report["requiresAttention"]
        )
    else:
        lines.append("- None")
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    server_version = "MigrationFactoryController/0.2"

    @property
    def store(self) -> RunStore:
        return self.server.store  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:
        print(json.dumps({"at": utc_now(), "remote": self.client_address[0], "message": fmt % args}))

    def send_json(self, status: HTTPStatus, value: Any) -> None:
        body = json.dumps(value, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authenticated(self) -> bool:
        expected = os.environ.get("FACTORY_CONTROL_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        return bool(expected) and hmac.compare_digest(supplied, f"Bearer {expected}")

    def idempotency_key(self) -> str:
        value = self.headers.get("Idempotency-Key")
        if value is None:
            raise ControllerError("Idempotency-Key header is required")
        return validate_short_identifier(value, "Idempotency-Key")

    def replay(self, scope: str, key: str) -> bool:
        stored = self.store.idempotent_result(scope, key)
        if stored is None:
            return False
        status, response = stored
        self.send_json(status, response)
        return True

    def payload(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ControllerError("invalid Content-Length") from error
        if length <= 0 or length > MAX_BODY_BYTES:
            raise ControllerError("request body size is invalid", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            value = json.loads(self.rfile.read(length))
        except json.JSONDecodeError as error:
            raise ControllerError("request body must be valid JSON") from error
        if not isinstance(value, dict):
            raise ControllerError("request body must be a JSON object")
        return value

    def route(self) -> tuple[list[str], str]:
        path = urlparse(self.path).path.rstrip("/") or "/"
        return [part for part in path.split("/") if part], path

    def do_GET(self) -> None:  # noqa: N802
        try:
            parts, path = self.route()
            if path == "/health":
                self.send_json(HTTPStatus.OK, {"status": "ok"})
                return
            if not self.authenticated():
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
                return
            if len(parts) == 3 and parts[:2] == ["v1", "runs"]:
                with STATE_LOCK:
                    self.send_json(HTTPStatus.OK, self.store.load(parts[2]))
                return
            if len(parts) == 4 and parts[:2] == ["v1", "runs"] and parts[3] == "morning-report":
                with STATE_LOCK:
                    self.send_json(HTTPStatus.OK, morning_report(self.store.load(parts[2])))
                return
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except ControllerError as error:
            self.send_json(error.status, {"error": str(error)})

    def do_POST(self) -> None:  # noqa: N802
        try:
            if not self.authenticated():
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
                return
            parts, path = self.route()
            payload = self.payload()
            with STATE_LOCK:
                if path == "/v1/runs/admit":
                    state = self.store.admit(payload.get("requestPath", ""))
                    self.send_json(HTTPStatus.CREATED, state)
                    return
                if len(parts) == 4 and parts[:2] == ["v1", "runs"] and parts[3] == "next":
                    key = self.idempotency_key()
                    scope = f"run:{parts[2]}:next"
                    if self.replay(scope, key):
                        return
                    state = self.store.load(parts[2])
                    worker_id = validate_short_identifier(payload.get("workerId"), "workerId")
                    lease_seconds = validate_lease_seconds(
                        payload.get("leaseSeconds", DEFAULT_LEASE_SECONDS)
                    )
                    if "estimatedCloudAmount" not in payload:
                        raise ControllerError("estimatedCloudAmount is required")
                    recovered = recover_expired_tasks(state)
                    task = next_task(
                        state,
                        worker_id=worker_id,
                        lease_seconds=lease_seconds,
                        estimated_cloud_amount=payload["estimatedCloudAmount"],
                    )
                    response = {"run": state, "task": task, "recovered": recovered}
                    self.store.save(
                        state,
                        "task-dispatched" if task else "dispatch-empty",
                        {
                            "taskId": task["id"] if task else None,
                            "attemptId": task.get("attemptId") if task else None,
                            "workerId": worker_id,
                            "recovered": recovered,
                        },
                        (scope, key, HTTPStatus.OK, response),
                    )
                    self.send_json(HTTPStatus.OK, response)
                    return
                if (
                    len(parts) == 6
                    and parts[:2] == ["v1", "runs"]
                    and parts[3] == "tasks"
                    and parts[5] == "heartbeat"
                ):
                    key = self.idempotency_key()
                    scope = f"run:{parts[2]}:task:{parts[4]}:heartbeat"
                    if self.replay(scope, key):
                        return
                    state = self.store.load(parts[2])
                    task = heartbeat_task(state, parts[4], payload)
                    response = {"run": state, "task": task}
                    self.store.save(
                        state,
                        "task-heartbeat",
                        {
                            "taskId": parts[4],
                            "attemptId": task["attemptId"],
                            "leaseExpiresAt": task["leaseExpiresAt"],
                        },
                        (scope, key, HTTPStatus.OK, response),
                    )
                    self.send_json(HTTPStatus.OK, response)
                    return
                if (
                    len(parts) == 6
                    and parts[:2] == ["v1", "runs"]
                    and parts[3] == "tasks"
                    and parts[5] == "result"
                ):
                    key = self.idempotency_key()
                    scope = f"run:{parts[2]}:task:{parts[4]}:result"
                    if self.replay(scope, key):
                        return
                    state = self.store.load(parts[2])
                    validate_short_identifier(payload.get("attemptId"), "attemptId")
                    task = record_result(state, parts[4], payload)
                    response = {"run": state, "task": task}
                    self.store.save(
                        state,
                        "task-result",
                        {"taskId": parts[4], "status": task["status"]},
                        (scope, key, HTTPStatus.OK, response),
                    )
                    self.send_json(HTTPStatus.OK, response)
                    return
                if len(parts) == 4 and parts[:2] == ["v1", "runs"] and parts[3] == "stop":
                    state = self.store.load(parts[2])
                    state["status"] = "stopped"
                    state["stopReason"] = str(payload.get("reason", "operator-stop"))[:200]
                    self.store.save(state, "run-stopped", {"reason": state["stopReason"]})
                    self.send_json(HTTPStatus.OK, state)
                    return
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except ControllerError as error:
            self.send_json(error.status, {"error": str(error)})
        except (OSError, json.JSONDecodeError, yaml.YAMLError) as error:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"controller storage error: {error}"})


def main() -> None:
    input_root = Path(os.environ.get("FACTORY_INPUT_ROOT", "/factory-input"))
    runs_root = Path(os.environ.get("FACTORY_RUNS_ROOT", "/factory-runs"))
    if not os.environ.get("FACTORY_CONTROL_TOKEN"):
        raise SystemExit("FACTORY_CONTROL_TOKEN must be set")
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    server.store = RunStore(input_root, runs_root)  # type: ignore[attr-defined]
    server.serve_forever()


if __name__ == "__main__":
    main()

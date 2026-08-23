#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import threading
import uuid
from datetime import datetime, timezone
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
        path = self.run_directory(run_id) / "state.json"
        if not path.is_file():
            raise ControllerError("run not found", HTTPStatus.NOT_FOUND)
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ControllerError("stored run state is invalid", HTTPStatus.INTERNAL_SERVER_ERROR)
        return value

    def save(self, state: dict[str, Any], event_type: str, details: dict[str, Any]) -> None:
        directory = self.run_directory(state["runId"])
        state["updatedAt"] = utc_now()
        atomic_json(directory / "state.json", state)
        event = {
            "at": state["updatedAt"],
            "runId": state["runId"],
            "type": event_type,
            "details": details,
        }
        with (directory / "audit.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, sort_keys=True) + "\n")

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
            "schemaVersion": 1,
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


def enforce_budget(state: dict[str, Any]) -> None:
    elapsed = (datetime.now(timezone.utc) - parse_time(state["createdAt"])).total_seconds() / 60
    if elapsed > state["budget"]["maxDurationMinutes"]:
        state["status"] = "stopped"
        state["stopReason"] = "budget-exhausted"
    if state["usage"]["cloudAmount"] > state["budget"]["maxCloudAmount"]:
        state["status"] = "stopped"
        state["stopReason"] = "budget-exhausted"


def next_task(state: dict[str, Any]) -> dict[str, Any] | None:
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
            task["status"] = "running"
            task["attempts"] += 1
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


def record_result(state: dict[str, Any], task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    task = task_map(state).get(task_id)
    if task is None:
        raise ControllerError("task not found", HTTPStatus.NOT_FOUND)
    if task["status"] != "running":
        raise ControllerError("only a running task can accept a result", HTTPStatus.CONFLICT)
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
    cloud_amount = payload.get("cloudAmount", 0)
    if not isinstance(cloud_amount, (int, float)) or isinstance(cloud_amount, bool) or cloud_amount < 0:
        raise ControllerError("cloudAmount must be a non-negative number")
    state["usage"]["cloudAmount"] = round(state["usage"]["cloudAmount"] + cloud_amount, 6)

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

    task["lastReason"] = reason
    task["evidenceRefs"] = evidence
    if outcome == "failed" and task["attempts"] <= state["budget"]["maxRetriesPerTask"]:
        task["status"] = "pending"
    else:
        task["status"] = outcome
    enforce_budget(state)
    if outcome == "failed" and not state["continueIndependentTasksAfterFailure"]:
        state["status"] = "stopped"
        state["stopReason"] = "retry-limit"
    return task


class Handler(BaseHTTPRequestHandler):
    server_version = "MigrationFactoryController/0.1"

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
                    state = self.store.load(parts[2])
                    task = next_task(state)
                    self.store.save(
                        state,
                        "task-dispatched" if task else "dispatch-empty",
                        {"taskId": task["id"] if task else None},
                    )
                    self.send_json(HTTPStatus.OK, {"run": state, "task": task})
                    return
                if (
                    len(parts) == 6
                    and parts[:2] == ["v1", "runs"]
                    and parts[3] == "tasks"
                    and parts[5] == "result"
                ):
                    state = self.store.load(parts[2])
                    task = record_result(state, parts[4], payload)
                    self.store.save(state, "task-result", {"taskId": parts[4], "status": task["status"]})
                    self.send_json(HTTPStatus.OK, {"run": state, "task": task})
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

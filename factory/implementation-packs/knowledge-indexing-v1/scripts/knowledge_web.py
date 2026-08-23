#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from knowledge_answer import answer_question
from knowledge_retrieval import RetrievalError, connect, search


WEB_ROOT = Path(__file__).resolve().parent / "web"
MAX_BODY_BYTES = 16_384
SEARCH_LOCK = threading.Lock()
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
}


def latest_factory_run(runs_root: Path) -> dict[str, Any]:
    candidates: list[tuple[float, dict[str, Any]]] = []
    if runs_root.is_dir():
        for state_path in runs_root.glob("*/state.json"):
            try:
                value = json.loads(state_path.read_text(encoding="utf-8"))
                if isinstance(value, dict):
                    candidates.append((state_path.stat().st_mtime, value))
            except (OSError, json.JSONDecodeError):
                continue
    if not candidates:
        return {"status": "no-runs", "run": None}
    state = max(candidates, key=lambda item: item[0])[1]
    tasks = state.get("tasks", []) if isinstance(state.get("tasks"), list) else []
    safe_tasks = [
        {
            "id": task.get("id"),
            "kind": task.get("kind"),
            "risk": task.get("risk"),
            "route": task.get("route"),
            "status": task.get("status"),
            "attempts": task.get("attempts", 0),
            "maximumPhase": task.get("maximumPhase"),
        }
        for task in tasks
        if isinstance(task, dict)
    ]
    terminal = {"succeeded", "failed", "blocked"}
    current = next((task for task in safe_tasks if task["status"] == "running"), None)
    if current is None:
        current = next((task for task in reversed(safe_tasks) if task["status"] in terminal), None)
    completed = sum(task["status"] in terminal for task in safe_tasks)
    updated_at = state.get("updatedAt")
    stale = False
    try:
        updated = datetime.fromisoformat(str(updated_at).replace("Z", "+00:00"))
        stale = state.get("status") in {"admitted", "running"} and (
            datetime.now(timezone.utc) - updated
        ).total_seconds() > 120
    except (TypeError, ValueError):
        stale = state.get("status") in {"admitted", "running"}
    usage = state.get("usage", {}) if isinstance(state.get("usage"), dict) else {}
    request = state.get("request", {}) if isinstance(state.get("request"), dict) else {}
    return {
        "status": "ready",
        "run": {
            "runId": state.get("runId"),
            "requestId": request.get("id"),
            "jobType": request.get("jobType"),
            "status": state.get("status"),
            "stopReason": state.get("stopReason"),
            "createdAt": state.get("createdAt"),
            "updatedAt": updated_at,
            "stale": stale,
            "progress": {
                "completed": completed,
                "total": len(safe_tasks),
                "percent": round(completed * 100 / len(safe_tasks)) if safe_tasks else 0,
            },
            "currentTask": current,
            "tasks": safe_tasks,
            "usage": {
                "localInvocations": usage.get("localInvocations", 0),
                "cloudInvocations": usage.get("cloudInvocations", 0),
                "cloudInputTokens": usage.get("cloudInputTokens", 0),
                "cloudOutputTokens": usage.get("cloudOutputTokens", 0),
                "cloudAmount": usage.get("cloudAmount", 0),
            },
        },
    }


def configuration() -> dict[str, Any]:
    revision = os.environ.get("KNOWLEDGE_MODEL_REVISION", "").strip()
    if not revision:
        raise RetrievalError("KNOWLEDGE_MODEL_REVISION is required")
    return {
        "model_ref": os.environ.get("KNOWLEDGE_MODEL_REF", "BAAI/bge-m3"),
        "model_revision": revision,
        "dimensions": int(os.environ.get("KNOWLEDGE_MODEL_DIMENSIONS", "1024")),
        "classification_ceiling": os.environ.get(
            "KNOWLEDGE_WEB_CLASSIFICATION_CEILING", "internal"
        ),
        "device": os.environ.get("KNOWLEDGE_QUERY_DEVICE", "auto"),
    }


class KnowledgeHandler(BaseHTTPRequestHandler):
    server_version = "LocalKnowledge/1"

    def log_message(self, format: str, *args: Any) -> None:
        # Do not log query bodies or result content. The standard access line contains only the path.
        super().log_message(format, *args)

    def security_headers(self, content_type: str) -> None:
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
        )

    def send_bytes(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.security_headers(content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: HTTPStatus, value: Any) -> None:
        self.send_bytes(
            status,
            json.dumps(value, ensure_ascii=False, default=str).encode("utf-8"),
            "application/json; charset=utf-8",
        )

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/health":
            try:
                with connect() as connection, connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT count(*) FROM knowledge_chunk_sets WHERE status='active'"
                    )
                    active_sets = int(cursor.fetchone()[0])
                self.send_json(HTTPStatus.OK, {"status": "ready", "activeChunkSets": active_sets})
            except Exception as error:
                self.log_error("health check failed: %s", type(error).__name__)
                self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"status": "unavailable"})
            return
        if path == "/api/factory/latest":
            runs_root = Path(os.environ.get("FACTORY_RUNS_ROOT", "/factory-runs"))
            self.send_json(HTTPStatus.OK, latest_factory_run(runs_root))
            return
        asset = ASSETS.get(path)
        if asset is None:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not-found"})
            return
        filename, content_type = asset
        try:
            body = (WEB_ROOT / filename).read_bytes()
        except OSError:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "asset-unavailable"})
            return
        self.send_bytes(HTTPStatus.OK, body, content_type)

    def allowed_origin(self) -> bool:
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        parsed = urlsplit(origin)
        return parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"}

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path not in {"/api/search", "/api/answer"}:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not-found"})
            return
        if not self.allowed_origin():
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "origin-not-allowed"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "json-required"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "invalid-body-size"})
            return
        try:
            request = json.loads(self.rfile.read(length))
            if not isinstance(request, dict):
                raise ValueError("request must be an object")
            query = request.get("query", "").strip()
            limit = int(request.get("limit", 8))
            metadata_only = bool(request.get("metadataOnly", False))
            if not 3 <= len(query) <= 1000 or not 1 <= limit <= 20:
                raise ValueError("invalid request")
        except (ValueError, TypeError, json.JSONDecodeError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid-request"})
            return
        try:
            settings = configuration()
            with SEARCH_LOCK:
                if path == "/api/answer":
                    value = answer_question(
                        query,
                        settings,
                        min(limit, 10),
                        request.get("verifyCurrent") is True,
                        request.get("cloudProviders") if isinstance(request.get("cloudProviders"), str) else None,
                    )
                else:
                    rows = search(
                        None,
                        query,
                        settings["model_ref"],
                        settings["model_revision"],
                        settings["dimensions"],
                        settings["classification_ceiling"],
                        limit,
                        max(40, limit * 4),
                        settings["device"],
                        False,
                        include_text=not metadata_only,
                    )
                    value = {"results": rows, "count": len(rows)}
            self.send_json(HTTPStatus.OK, value)
        except Exception as error:
            self.log_error("search failed: %s", type(error).__name__)
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "search-failed"})


def main() -> None:
    configuration()
    host = os.environ.get("KNOWLEDGE_WEB_HOST", "0.0.0.0")
    port = int(os.environ.get("KNOWLEDGE_WEB_PORT", "8770"))
    server = ThreadingHTTPServer((host, port), KnowledgeHandler)
    internal_host = os.environ.get("KNOWLEDGE_WEB_INTERNAL_HOST", "").strip()
    if internal_host:
        internal_port = int(os.environ.get("KNOWLEDGE_WEB_INTERNAL_PORT", "8771"))
        internal_server = ThreadingHTTPServer((internal_host, internal_port), KnowledgeHandler)
        threading.Thread(target=internal_server.serve_forever, daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()

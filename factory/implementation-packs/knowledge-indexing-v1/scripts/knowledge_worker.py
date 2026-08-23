#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import threading
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import knowledge_factory


MAX_BODY_BYTES = 64 * 1024
RUN_ID = re.compile(r"^[a-z][a-z0-9-]{0,63}--[0-9a-f]{12}$")
REQUEST_ID = re.compile(r"^[a-z][a-z0-9-]{0,47}$")
STATE_LOCK = threading.RLock()
PROCESSES: dict[str, subprocess.Popen[bytes]] = {}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(f"{path.suffix}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


class WorkerError(ValueError):
    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST) -> None:
        super().__init__(message)
        self.status = status


class KnowledgeRunStore:
    def __init__(
        self,
        input_root: Path,
        books_root: Path,
        workspace_root: Path,
        runs_root: Path,
        public_base_url: str,
    ) -> None:
        self.input_root = input_root.resolve()
        self.books_root = books_root.resolve()
        self.workspace_root = workspace_root.resolve()
        self.runs_root = runs_root.resolve()
        self.public_base_url = public_base_url.rstrip("/")
        self.runs_root.mkdir(parents=True, exist_ok=True)

    def request_path(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise WorkerError("requestPath must be a non-empty relative path")
        candidate = (self.input_root / relative_path).resolve()
        if Path(relative_path).is_absolute() or not within(candidate, self.input_root):
            raise WorkerError("requestPath must remain inside the configured input root")
        if not candidate.is_file():
            raise WorkerError("knowledge indexing request does not exist")
        return candidate

    def run_directory(self, run_id: str) -> Path:
        if not RUN_ID.fullmatch(run_id):
            raise WorkerError("invalid run ID")
        directory = (self.runs_root / run_id).resolve()
        if not within(directory, self.runs_root):
            raise WorkerError("run path escapes configured runs root")
        return directory

    def validate_request_paths(self, request: dict[str, Any]) -> None:
        source = Path(request["_sourceRoot"]).resolve()
        workspace = Path(request["_workspaceRoot"]).resolve()
        if not within(source, self.books_root):
            raise WorkerError("source.rootPath must remain inside the configured books root")
        if not within(workspace, self.workspace_root):
            raise WorkerError("workspace.rootPath must remain inside the configured workspace root")

    def load(self, run_id: str) -> dict[str, Any]:
        path = self.run_directory(run_id) / "state.json"
        if not path.is_file():
            raise WorkerError("run not found", HTTPStatus.NOT_FOUND)
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise WorkerError("stored run state is invalid", HTTPStatus.INTERNAL_SERVER_ERROR)
        return value

    def save(self, state: dict[str, Any]) -> None:
        state["updatedAt"] = utc_now()
        atomic_json(self.run_directory(state["runId"]) / "state.json", state)

    def active_for_request(self, request_sha256: str) -> dict[str, Any] | None:
        for path in self.runs_root.glob("*/state.json"):
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if state.get("requestSha256") == request_sha256 and self.refresh(state).get("status") == "running":
                return state
        return None

    def start(self, relative_request_path: str) -> dict[str, Any]:
        request_path = self.request_path(relative_request_path)
        request = knowledge_factory.load_request(request_path)
        self.validate_request_paths(request)
        request_hash = hashlib.sha256(request_path.read_bytes()).hexdigest()
        active = self.active_for_request(request_hash)
        if active is not None:
            return active
        request_id = str(request["request"]["id"])
        if not REQUEST_ID.fullmatch(request_id):
            raise WorkerError("request.id must be a lowercase slug of at most 48 characters")
        run_id = f"{request_id}--{uuid.uuid4().hex[:12]}"
        directory = self.run_directory(run_id)
        directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        log_path = directory / "worker.log"
        log_stream = log_path.open("wb")
        process = subprocess.Popen(
            [sys.executable, str(Path(knowledge_factory.__file__).resolve()), "run", str(request_path)],
            stdin=subprocess.DEVNULL,
            stdout=log_stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        log_stream.close()
        PROCESSES[run_id] = process
        state = {
            "schemaVersion": 1,
            "runId": run_id,
            "requestId": request_id,
            "requestSha256": request_hash,
            "requestPath": request_path.as_posix(),
            "workspacePath": request["_workspaceRoot"],
            "pid": process.pid,
            "status": "running",
            "exitCode": None,
            "startedAt": utc_now(),
            "updatedAt": utc_now(),
        }
        self.save(state)
        return state

    def refresh(self, state: dict[str, Any]) -> dict[str, Any]:
        if state.get("status") != "running":
            return state
        process = PROCESSES.get(state["runId"])
        exit_code = process.poll() if process is not None else None
        if process is None:
            try:
                os.kill(int(state["pid"]), 0)
            except (OSError, ValueError):
                exit_code = 1
        if exit_code is not None:
            state["exitCode"] = exit_code
            state["status"] = "succeeded" if exit_code == 0 else "failed"
            self.save(state)
        return state

    def public_status(self, state: dict[str, Any]) -> dict[str, Any]:
        state = self.refresh(state)
        progress_path = Path(state["workspacePath"]) / "progress.json"
        progress: dict[str, Any] = {}
        if progress_path.is_file():
            try:
                value = json.loads(progress_path.read_text(encoding="utf-8"))
                if isinstance(value, dict):
                    progress = value
            except (OSError, json.JSONDecodeError):
                pass
        return {
            "runId": state["runId"],
            "status": state["status"],
            "exitCode": state["exitCode"],
            "stage": progress.get("stage", "starting"),
            "overallPercent": progress.get("overallPercent", 0),
            "counts": progress.get("counts", {}),
            "startedAt": state["startedAt"],
            "updatedAt": state["updatedAt"],
            "statusUrl": f"{self.public_base_url}/v1/runs/{state['runId']}",
        }


class Handler(BaseHTTPRequestHandler):
    store: KnowledgeRunStore
    token: str

    def log_message(self, format: str, *args: Any) -> None:
        return

    def send_json(self, status: HTTPStatus, value: dict[str, Any]) -> None:
        body = json.dumps(value, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authorized(self) -> bool:
        supplied = self.headers.get("Authorization", "")
        expected = f"Bearer {self.token}"
        return hmac.compare_digest(supplied, expected)

    def require_authorization(self) -> bool:
        if self.authorized():
            return True
        self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
        return False

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY_BYTES:
            raise WorkerError("request body size is invalid")
        try:
            value = json.loads(self.rfile.read(length))
        except json.JSONDecodeError as error:
            raise WorkerError("request body must be JSON") from error
        if not isinstance(value, dict):
            raise WorkerError("request body must be an object")
        return value

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            self.send_json(HTTPStatus.OK, {"status": "healthy"})
            return
        if not self.require_authorization():
            return
        match = re.fullmatch(r"/v1/runs/([^/]+)", path)
        try:
            if match:
                with STATE_LOCK:
                    state = self.store.load(match.group(1))
                    self.send_json(HTTPStatus.OK, self.store.public_status(state))
                return
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except WorkerError as error:
            self.send_json(error.status, {"error": str(error)})

    def do_POST(self) -> None:
        if not self.require_authorization():
            return
        path = urlparse(self.path).path
        try:
            if path == "/v1/runs":
                payload = self.read_json()
                with STATE_LOCK:
                    state = self.store.start(payload.get("requestPath"))
                    self.send_json(HTTPStatus.ACCEPTED, self.store.public_status(state))
                return
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except WorkerError as error:
            self.send_json(error.status, {"error": str(error)})
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            self.send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(error)})


def main() -> int:
    input_value = os.environ.get("KNOWLEDGE_INPUT_ROOT", "")
    books_value = os.environ.get("KNOWLEDGE_BOOKS_ROOT", "")
    workspace_value = os.environ.get("KNOWLEDGE_WORKSPACE_ROOT", "")
    runs_value = os.environ.get("KNOWLEDGE_RUNS_ROOT", "")
    input_root = Path(input_value).expanduser()
    books_root = Path(books_value).expanduser()
    workspace_root = Path(workspace_value).expanduser()
    runs_root = Path(runs_value).expanduser()
    token = os.environ.get("KNOWLEDGE_WORKER_TOKEN", "")
    host = os.environ.get("KNOWLEDGE_WORKER_HOST", "127.0.0.1")
    port = int(os.environ.get("KNOWLEDGE_WORKER_PORT", "8090"))
    public_base_url = os.environ.get("KNOWLEDGE_WORKER_PUBLIC_URL", f"http://127.0.0.1:{port}")
    if not all((input_value, books_value, workspace_value, runs_value)):
        print("All KNOWLEDGE_*_ROOT paths are required", file=sys.stderr)
        return 2
    if not input_root.is_dir() or not books_root.is_dir() or not workspace_root.is_dir():
        print("Knowledge input, books, and workspace roots must exist", file=sys.stderr)
        return 2
    if len(token) < 32:
        print("KNOWLEDGE_WORKER_TOKEN must contain at least 32 characters", file=sys.stderr)
        return 2
    Handler.store = KnowledgeRunStore(
        input_root,
        books_root,
        workspace_root,
        runs_root,
        public_base_url,
    )
    Handler.token = token
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Knowledge worker listening on {host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

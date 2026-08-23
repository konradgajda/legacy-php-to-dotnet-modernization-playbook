#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from knowledge_retrieval import RetrievalError


def enabled() -> bool:
    return os.environ.get("KNOWLEDGE_CLOUD_VERIFY_ENABLED", "false").lower() == "true"


def original_question_payload(question: str) -> dict[str, Any]:
    value = question.strip()
    if not value or len(value) > 1000:
        raise RetrievalError("Cloud verification question must contain 1-1000 characters")
    return {
        "model": os.environ.get("KNOWLEDGE_CLOUD_MODEL", "gpt-5.4"),
        "instructions": (
            "Answer in Polish. Independently verify the user's question against current primary sources. "
            "Prefer official vendor documentation, standards bodies, legislation, and original research. "
            "Separate established facts, context-dependent recommendations, and unresolved uncertainty. "
            "Do not assume that any local library guidance is current; you have not received that library."
        ),
        "input": value,
        "tools": [{"type": "web_search"}],
        "include": ["web_search_call.action.sources"],
        "max_output_tokens": int(os.environ.get("KNOWLEDGE_CLOUD_TOKENS", "1600")),
        "store": False,
    }


def _response_text(response: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in response.get("output", []):
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if isinstance(content, dict) and content.get("type") == "output_text":
                value = content.get("text")
                if isinstance(value, str) and value.strip():
                    parts.append(value.strip())
    if not parts:
        raise RetrievalError("Cloud verifier returned no answer text")
    return "\n\n".join(parts)


def _sources(response: dict[str, Any]) -> list[dict[str, str]]:
    found: dict[str, dict[str, str]] = {}
    for item in response.get("output", []):
        if not isinstance(item, dict):
            continue
        candidates = list(item.get("sources", []))
        for content in item.get("content", []):
            if isinstance(content, dict):
                candidates.extend(content.get("annotations", []))
        for source in candidates:
            if not isinstance(source, dict):
                continue
            url = source.get("url")
            if isinstance(url, str) and url.startswith(("https://", "http://")):
                title = source.get("title") if isinstance(source.get("title"), str) else url
                found[url] = {"title": title, "url": url}
    return list(found.values())[:20]


def verify_current(question: str) -> dict[str, Any]:
    if not enabled():
        return {"status": "not-configured", "answer": None, "sources": []}
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return {"status": "missing-credential", "answer": None, "sources": []}
    endpoint = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/responses"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(original_question_payload(question)).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            value = json.load(response)
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as error:
        raise RetrievalError(f"Cloud verifier is unavailable: {type(error).__name__}") from error
    if not isinstance(value, dict):
        raise RetrievalError("Cloud verifier returned an invalid response")
    return {
        "status": "verified-current-perspective",
        "answer": _response_text(value),
        "sources": _sources(value),
        "model": value.get("model"),
        "responseId": value.get("id"),
        "dataSent": "original-question-only",
        "storedByRequest": False,
    }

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


def providers(requested: str | None = None) -> list[str]:
    configured = os.environ.get("KNOWLEDGE_CLOUD_PROVIDERS", "openai,github")
    value = configured if requested is None else requested.replace("both", "openai,github")
    values = [item.strip().lower() for item in value.split(",")]
    selected = [item for item in values if item in {"openai", "github"}]
    allowed = {item.strip().lower() for item in configured.split(",")}
    return [item for item in dict.fromkeys(selected) if item in allowed]


def original_question_payload(question: str) -> dict[str, Any]:
    value = question.strip()
    if not value or len(value) > 1000:
        raise RetrievalError("Cloud verification question must contain 1-1000 characters")
    return {
        "model": os.environ.get("KNOWLEDGE_CLOUD_MODEL", "gpt-5.4"),
        "instructions": (
            "Answer in English. Independently verify the user's question against current primary sources. "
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


def _openai(question: str) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return {"provider": "openai", "status": "missing-credential", "answer": None, "sources": []}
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
        "provider": "openai",
        "status": "verified-current-perspective",
        "answer": _response_text(value),
        "sources": _sources(value),
        "model": value.get("model"),
        "responseId": value.get("id"),
        "dataSent": "original-question-only",
        "storedByRequest": False,
    }


def github_payload(question: str) -> dict[str, Any]:
    value = question.strip()
    if not value or len(value) > 1000:
        raise RetrievalError("Cloud verification question must contain 1-1000 characters")
    return {
        "model": os.environ.get("KNOWLEDGE_GITHUB_MODEL", "openai/gpt-4.1"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "Answer in English as an independent architecture reviewer. Separate durable guidance, "
                    "context-dependent recommendations, and uncertainty. You have not received the local library. "
                    "Do not claim live-current verification and recommend primary sources that should be checked."
                ),
            },
            {"role": "user", "content": value},
        ],
        "temperature": 0.1,
        "max_tokens": int(os.environ.get("KNOWLEDGE_CLOUD_TOKENS", "1600")),
    }


def _github(question: str) -> dict[str, Any]:
    token = os.environ.get("GITHUB_MODELS_TOKEN", "").strip()
    if not token:
        return {"provider": "github", "status": "missing-credential", "answer": None, "sources": []}
    endpoint = os.environ.get(
        "GITHUB_MODELS_URL", "https://models.github.ai/inference/chat/completions"
    )
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(github_payload(question)).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2026-03-10",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            value = json.load(response)
        answer = value["choices"][0]["message"]["content"]
    except (OSError, urllib.error.URLError, json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
        raise RetrievalError(f"GitHub Models verifier is unavailable: {type(error).__name__}") from error
    if not isinstance(answer, str) or not answer.strip():
        raise RetrievalError("GitHub Models verifier returned no answer text")
    return {
        "provider": "github",
        "status": "second-opinion-no-live-search",
        "answer": answer.strip(),
        "sources": [],
        "model": value.get("model"),
        "dataSent": "original-question-only",
    }


def verify_current(question: str, requested_providers: str | None = None) -> dict[str, Any]:
    if not enabled():
        return {"status": "not-configured", "providers": [], "answer": None, "sources": []}
    selected = providers(requested_providers)
    if not selected:
        return {"status": "provider-not-allowed", "providers": [], "answer": None, "sources": []}
    results = [
        _openai(question) if provider == "openai" else _github(question)
        for provider in selected
    ]
    completed = [item for item in results if item.get("answer")]
    return {
        "status": "completed" if len(completed) == len(results) else "partial-or-missing-credentials",
        "providers": results,
        "answer": "\n\n".join(
            f"[{item['provider']}]\n{item['answer']}" for item in completed
        ) or None,
        "sources": [source for item in completed for source in item.get("sources", [])],
        "dataSent": "original-question-only",
    }

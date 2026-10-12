"""Optional one-line summaries. The reader works with no API key."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol

from repo_reader.model import FileRecord


class Summarizer(Protocol):
    def summarize(
        self,
        *,
        path: str,
        language: str,
        docstring: str,
        outline: str,
        excerpt: str,
    ) -> str | None: ...


class NullSummarizer:
    def summarize(self, **kwargs: str) -> None:
        return None


class ChatCompletionsSummarizer:
    """Any provider that speaks the OpenAI chat-completions JSON API."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 40) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def summarize(
        self,
        *,
        path: str,
        language: str,
        docstring: str,
        outline: str,
        excerpt: str,
    ) -> str | None:
        prompt = (
            "Write one short sentence on what this file is for. "
            "Plain text, no markdown.\n\n"
            f"File: {path} ({language})\n"
            f"Docstring: {docstring[:500]}\n"
            f"Outline: {outline[:800]}\n"
            f"Excerpt:\n{excerpt[:1200]}"
        )
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "max_tokens": 80,
            "messages": [
                {"role": "user", "content": prompt},
            ],
        }
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            body = json.loads(response.read().decode())
        text = str(body["choices"][0]["message"]["content"]).strip()
        line = text.splitlines()[0].strip().strip('"')
        return line[:240] if line else None


def summarizer_from_env(
    *,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
) -> ChatCompletionsSummarizer:
    key = api_key or os.environ.get("REPO_READER_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("No API key in REPO_READER_LLM_API_KEY or OPENAI_API_KEY")
    return ChatCompletionsSummarizer(
        base_url or os.environ.get("REPO_READER_LLM_BASE_URL") or "https://api.openai.com/v1",
        key,
        model or os.environ.get("REPO_READER_LLM_MODEL") or "gpt-4o-mini",
    )


def _outline(record: FileRecord) -> str:
    lines = []
    for symbol in record.symbols:
        if symbol.kind == "method":
            lines.append(f"method {symbol.parent}.{symbol.name}")
        else:
            lines.append(f"{symbol.kind} {symbol.name}")
    return "\n".join(lines)


def _excerpt(source: str) -> str:
    return "\n".join(source.splitlines()[:80])


def apply_summaries(records: list[FileRecord], summarizer: Summarizer, *, limit: int = 40) -> int:
    """Fill ``summary`` on up to ``limit`` files. Returns how many were written."""
    written = 0
    candidates = [record for record in records if record.language == "python" and record.source]
    for record in candidates[:limit]:
        try:
            text = summarizer.summarize(
                path=record.path,
                language=record.language,
                docstring=record.docstring,
                outline=_outline(record),
                excerpt=_excerpt(record.source),
            )
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
            continue
        if text:
            record.summary = text
            written += 1
    return written

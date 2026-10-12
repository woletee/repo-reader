"""Analyzer registry. Importing ``repo_reader.analyze`` registers Python."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from repo_reader.model import FileRecord


class Analyzer(Protocol):
    extensions: tuple[str, ...]
    language: str

    def analyze(self, path: str, source: str) -> FileRecord: ...


_ANALYZERS: list[Analyzer] = []


def register(analyzer: Analyzer) -> Analyzer:
    """Insert an analyzer ahead of the built-in ones."""
    _ANALYZERS.insert(0, analyzer)
    return analyzer


def unregister(analyzer: Analyzer) -> None:
    _ANALYZERS.remove(analyzer)


def registered() -> list[Analyzer]:
    return list(_ANALYZERS)


def for_path(path: str) -> Analyzer | None:
    ext = Path(path).suffix.lower()
    for analyzer in _ANALYZERS:
        if ext in analyzer.extensions:
            return analyzer
    return None

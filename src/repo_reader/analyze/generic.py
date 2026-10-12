"""Source listing for languages without a structure analyzer."""

from __future__ import annotations

import re
from pathlib import Path

from repo_reader.model import FileRecord, Symbol

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

_LANG = {
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "javascript",
    ".tsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".c": "c",
    ".h": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".swift": "swift",
    ".scala": "scala",
    ".rb": "ruby",
    ".php": "php",
    ".lua": "lua",
    ".sh": "shell",
    ".bash": "shell",
    ".zsh": "shell",
    ".md": "markdown",
    ".rst": "rst",
    ".toml": "toml",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".json": "json",
    ".css": "css",
    ".html": "markup",
    ".sql": "sql",
    ".r": "r",
    ".jl": "julia",
    ".ex": "elixir",
    ".exs": "elixir",
    ".clj": "clojure",
    ".hs": "haskell",
    ".ml": "ocaml",
    ".fs": "fsharp",
}


def language_for(path: str) -> str:
    return _LANG.get(Path(path).suffix.lower(), "text")


def _loc(source: str) -> int:
    return sum(1 for line in source.splitlines() if line.strip())


def _leading_comment(source: str) -> str:
    lines: list[str] = []
    for line in source.splitlines():
        stripped = line.strip()
        if not stripped:
            if lines:
                break
            continue
        if stripped.startswith(("//", "#", "--")):
            lines.append(stripped.lstrip("/#- ").strip())
            continue
        break
    return " ".join(lines)[:400]


class GenericAnalyzer:
    extensions: tuple[str, ...] = ()
    language = "text"

    def analyze(self, path: str, source: str) -> FileRecord:
        language = language_for(path)
        symbols: list[Symbol] = []
        doc = ""
        if language == "markdown":
            paras: list[str] = []
            for i, line in enumerate(source.splitlines(), 1):
                match = _HEADING.match(line)
                if match:
                    symbols.append(Symbol(match.group(2)[:120], "heading", i))
                    continue
                if line.startswith("#"):
                    continue
                if not line.strip():
                    if paras:
                        break
                    continue
                paras.append(line.strip())
            doc = " ".join(paras)[:500]
        else:
            doc = _leading_comment(source)
        return FileRecord(
            path=path,
            language=language,
            docstring=doc,
            loc=_loc(source),
            symbols=symbols,
            source=source,
        )

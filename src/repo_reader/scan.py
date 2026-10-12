"""Walk a checkout and build a repository index."""

from __future__ import annotations

import os
import re
from pathlib import Path

import repo_reader.analyze  # noqa: F401  (registers Python)
from repo_reader.analyze.generic import GenericAnalyzer
from repo_reader.analyze.registry import for_path
from repo_reader.diagram import diagrams_for
from repo_reader.model import FileRecord, ImportRef, Package, RepoIndex, RepoMeta

SOURCE_EXT = {
    ".py",
    ".pyi",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".kts",
    ".c",
    ".h",
    ".cc",
    ".cpp",
    ".hpp",
    ".cs",
    ".swift",
    ".scala",
    ".rb",
    ".php",
    ".lua",
    ".sh",
    ".bash",
    ".zsh",
    ".md",
    ".rst",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".css",
    ".html",
    ".sql",
    ".r",
    ".jl",
    ".ex",
    ".exs",
    ".clj",
    ".hs",
    ".ml",
    ".fs",
}

BARE_NAMES = {"dockerfile", "makefile", "license", "gemfile", "rakefile"}
SKIP_NAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}
PRUNE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".eggs",
    "site-packages",
}

DEFAULT_EXCLUDES = [
    "**/.git/**",
    "**/node_modules/**",
    "**/.venv/**",
    "**/venv/**",
    "**/__pycache__/**",
    "**/dist/**",
    "**/build/**",
    "**/.eggs/**",
    "**/.tox/**",
    "**/.mypy_cache/**",
    "**/.pytest_cache/**",
    "**/site-packages/**",
    "**/*.min.js",
    "**/*.min.css",
]

_GENERIC = GenericAnalyzer()


def compile_glob(pattern: str) -> re.Pattern[str]:
    """Compile a repo-relative glob. ``*.py`` matches in any directory."""
    raw = pattern.replace("\\", "/").strip()
    if raw.startswith("./"):
        raw = raw[2:]
    raw = raw.strip("/")
    if not raw:
        return re.compile(r"^$")
    if not any(ch in raw for ch in "*?["):
        body = re.escape(raw) + r"(?:/.*)?"
        if "/" not in raw:
            body = r"(?:.*/)?" + body
        return re.compile("^" + body + "$")
    body = _glob_body(raw)
    if "/" not in raw and not raw.startswith("**"):
        expr = r"(?:.*/)?" + body
    elif raw.startswith("**"):
        expr = body
    else:
        expr = f"(?:{body}|(?:.*/){body})"
    return re.compile("^" + expr + "$")


def _glob_body(pattern: str) -> str:
    i = 0
    out: list[str] = []
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return "".join(out)


def _matches(path: str, patterns: list[re.Pattern[str]]) -> bool:
    return any(pattern.search(path) for pattern in patterns)


def iter_source_files(
    root: Path,
    *,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    max_files: int = 2000,
    max_file_bytes: int = 400_000,
) -> tuple[list[tuple[str, str]], int]:
    """Return ``(relative path, text)`` pairs and how many matches were dropped."""
    includes = [compile_glob(item) for item in (include or [])]
    excludes = [compile_glob(item) for item in (list(DEFAULT_EXCLUDES) + list(exclude or []))]
    found: list[tuple[str, str]] = []
    matched = 0
    root = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).resolve().relative_to(root).as_posix()
        if rel_dir == ".":
            rel_dir = ""
        kept_dirs = []
        for name in dirnames:
            if name in PRUNE_DIRS:
                continue
            rel = f"{rel_dir}/{name}" if rel_dir else name
            if _matches(rel + "/x", excludes):
                continue
            kept_dirs.append(name)
        dirnames[:] = kept_dirs
        for name in filenames:
            if name.lower() in SKIP_NAMES:
                continue
            rel = f"{rel_dir}/{name}" if rel_dir else name
            if _matches(rel, excludes):
                continue
            suffix = Path(name).suffix.lower()
            if includes:
                if not _matches(rel, includes):
                    continue
            elif suffix not in SOURCE_EXT and name.lower() not in BARE_NAMES:
                continue
            path = Path(dirpath) / name
            try:
                size = path.stat().st_size
            except OSError:
                continue
            if size == 0 or size > max_file_bytes:
                continue
            try:
                blob = path.read_bytes()
            except OSError:
                continue
            if b"\0" in blob[:1024]:
                continue
            matched += 1
            found.append((rel, blob.decode("utf-8", errors="replace")))
    found.sort(key=lambda item: item[0])
    if len(found) > max_files:
        omitted = len(found) - max_files
        return found[:max_files], omitted
    return found, 0


def _src_prefix(paths: list[str]) -> str:
    py = [path for path in paths if path.endswith(".py")]
    under = [path for path in py if path.startswith("src/") and path.count("/") >= 2]
    if under and len(under) >= max(1, int(len(py) * 0.5)):
        return "src/"
    return ""


def module_of(rel: str, prefix: str) -> tuple[str, str]:
    """Return ``(module, package)`` for a repo-relative path."""
    path = rel[len(prefix) :] if prefix and rel.startswith(prefix) else rel
    if path.endswith(".py"):
        init = path.endswith("/__init__.py") or path == "__init__.py"
        if path == "__init__.py":
            module = ""
        elif init:
            module = path[: -len("/__init__.py")].replace("/", ".")
        else:
            module = path[:-3].replace("/", ".")
        package = module if init else module.rpartition(".")[0]
        return module, package
    stem = path.rsplit(".", 1)[0] if "." in Path(path).name else path
    return stem.replace("/", "."), ""


def _lookup(module: str, known: dict[str, str]) -> str | None:
    if not module:
        return None
    if module in known:
        return known[module]
    parts = module.split(".")
    while len(parts) > 1:
        parts.pop()
        key = ".".join(parts)
        if key in known:
            return known[key]
    return None


def _relative_module(package: str, level: int, module: str) -> str:
    parts = package.split(".") if package else []
    if level > 0:
        drop = level - 1
        if drop > len(parts):
            parts = []
        else:
            parts = parts[: len(parts) - drop] if drop else parts
    else:
        parts = []
    if module:
        parts.extend(part for part in module.split(".") if part)
    return ".".join(parts)


def _resolve_imports(record: FileRecord, known: dict[str, str]) -> None:
    for imp in record.imports:
        if imp.level:
            base = _relative_module(record.package, imp.level, imp.module)
        else:
            base = imp.module
        target = _lookup(base, known) if base else None
        name_targets: list[tuple[str, str]] = []
        for name in imp.names:
            if name == "*":
                continue
            sub = _lookup(f"{base}.{name}" if base else name, known)
            if sub:
                name_targets.append((name, sub))
        if target or name_targets:
            imp.internal = True
            imp.module = base
            imp.target = target or name_targets[0][1]
            imp.name_targets = name_targets
        elif imp.level:
            imp.module = "." * imp.level + (imp.module or "")


def _collapse_singletons(groups: dict[str, list[str]]) -> dict[str, list[str]]:
    """If every file under a cell shares one more directory, use that directory."""
    collapsed: dict[str, list[str]] = {}
    for key, files in groups.items():
        current = key
        while True:
            rels = []
            for path in files:
                if current == "(root)":
                    rels.append(path)
                elif path.startswith(current + "/"):
                    rels.append(path[len(current) + 1 :])
                else:
                    rels.append("")
            if not rels or any("/" not in rel for rel in rels):
                break
            heads = {rel.split("/", 1)[0] for rel in rels}
            if len(heads) != 1:
                break
            head = heads.pop()
            current = head if current == "(root)" else f"{current}/{head}"
        collapsed.setdefault(current, []).extend(files)
    return collapsed


def _group_score(groups: dict[str, list[str]]) -> tuple[int, int]:
    count = len(groups)
    total = sum(len(files) for files in groups.values()) or 1
    biggest = max((len(files) for files in groups.values()), default=0) / total
    spread = 0 if 4 <= count <= 12 else abs(count - 8)
    giant = 6 if biggest > 0.72 else 0
    too_many = 4 if count > 18 else 0
    return (spread + giant + too_many, count)


def group_packages(paths: list[str]) -> list[Package]:
    """Group files into overview cells.

    A shallow cut is kept when it already yields a handful of directories.
    A single wrapper folder such as ``src/click`` is folded into the cell name.
    """
    paths = sorted(set(paths))
    if not paths:
        return []

    def at_depth(depth: int) -> dict[str, list[str]]:
        groups: dict[str, list[str]] = {}
        for path in paths:
            dirs = path.split("/")[:-1]
            key = "(root)" if not dirs else "/".join(dirs[: min(depth, len(dirs))])
            groups.setdefault(key, []).append(path)
        return groups

    chosen = at_depth(1)
    best = _group_score(chosen)
    for depth in range(2, 6):
        nxt = at_depth(depth)
        if len(nxt) <= len(chosen):
            break
        score = _group_score(nxt)
        if score < best:
            chosen = nxt
            best = score
        else:
            break
    chosen = _collapse_singletons(chosen)
    names = _unique_names(list(chosen))
    return [Package(id=key, name=names[key], files=sorted(files)) for key, files in sorted(chosen.items())]


def _unique_names(ids: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for ident in ids:
        if ident == "(root)":
            out[ident] = "root"
            continue
        parts = ident.split("/")
        name = parts[-1]
        for length in range(1, len(parts) + 1):
            name = "/".join(parts[-length:])
            clash = False
            for other in ids:
                if other == ident:
                    continue
                if other == name or other.endswith("/" + name):
                    clash = True
                    break
            if not clash:
                break
        out[ident] = name
    return out


def index_repository(
    root: Path,
    meta: RepoMeta,
    *,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    max_files: int = 2000,
    max_file_bytes: int = 400_000,
) -> RepoIndex:
    blobs, omitted = iter_source_files(
        root,
        include=include,
        exclude=exclude,
        max_files=max_files,
        max_file_bytes=max_file_bytes,
    )
    meta.omitted = omitted
    prefix = _src_prefix([path for path, _ in blobs])
    records: list[FileRecord] = []
    for rel, text in blobs:
        analyzer = for_path(rel) or _GENERIC
        record = analyzer.analyze(rel, text)
        record.path = rel
        record.module, record.package = module_of(rel, prefix)
        records.append(record)
    known = {record.module: record.path for record in records if record.path.endswith(".py") and record.module}
    for record in records:
        if record.language == "python":
            _resolve_imports(record, known)
        record.diagrams = diagrams_for(record) if record.language == "python" else []
    packages = group_packages([record.path for record in records])
    return RepoIndex(meta=meta, files=records, packages=packages)

"""Assemble one self-contained HTML file."""

from __future__ import annotations

import base64
import gzip
import json
from collections import defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from repo_reader.model import RepoIndex

_HTML = Path(__file__).resolve().parent
_PKG = _HTML.parent


def _read(relative: str) -> str:
    return (_HTML / "static" / relative).read_text(encoding="utf-8")


def _font(name: str) -> str:
    return base64.b64encode((_PKG / "fonts" / name).read_bytes()).decode("ascii")


def _line(text: str, limit: int) -> str:
    stripped = text.strip()
    if not stripped:
        return ""
    first = stripped.splitlines()[0].strip()
    return first[:limit]


def _payload(index: RepoIndex) -> dict:
    imported: dict[str, list[str]] = defaultdict(list)
    for record in index.files:
        targets: set[str] = set()
        for imp in record.imports:
            if imp.target:
                targets.add(imp.target)
            for _name, path in imp.name_targets:
                targets.add(path)
        for target in targets:
            if target != record.path:
                imported[target].append(record.path)
    files = []
    for record in index.files:
        files.append(
            {
                "path": record.path,
                "module": record.module,
                "language": record.language,
                "doc": _line(record.docstring, 400),
                "summary": record.summary,
                "parseError": record.parse_error,
                "symbols": [
                    {
                        "name": symbol.name,
                        "kind": symbol.kind,
                        "line": symbol.lineno,
                        "sig": symbol.signature,
                        "doc": _line(symbol.docstring, 180),
                        "bases": symbol.bases,
                        "parent": symbol.parent,
                    }
                    for symbol in record.symbols
                ],
                "imports": [
                    {
                        "module": imp.module,
                        "names": imp.names,
                        "line": imp.lineno,
                        "internal": imp.internal,
                        "target": imp.target,
                        "nameTargets": imp.name_targets,
                    }
                    for imp in record.imports
                ],
                "importedBy": sorted(set(imported.get(record.path, []))),
                "diagrams": [
                    {
                        "title": diagram.title,
                        "kind": diagram.kind,
                        "line": diagram.lineno,
                        "caption": diagram.caption,
                        "svg": diagram.svg,
                    }
                    for diagram in record.diagrams
                    if diagram.svg
                ],
            }
        )
    meta = index.meta
    return {
        "meta": {
            "name": meta.name,
            "url": meta.url,
            "ref": meta.ref,
            "sha": meta.sha,
            "omitted": meta.omitted,
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        },
        "packages": [{"id": package.id, "name": package.name, "files": package.files} for package in index.packages],
        "files": files,
    }


def _json(data: object) -> str:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render_html(index: RepoIndex, *, theme: str = "dark") -> str:
    sources = {record.path: record.source for record in index.files}
    compressed = gzip.compress(json.dumps(sources, ensure_ascii=False).encode("utf-8"), mtime=0)
    src_b64 = base64.b64encode(compressed).decode("ascii")
    css = _read("app.css")
    script = _read("app.js")
    regular = _font("kalam-400.woff")
    bold = _font("kalam-700.woff")
    name = index.meta.name or "repository"
    title = escape(f"{name} reader")
    heading = escape(name)
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{escape(theme)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
@font-face{{font-family:'Hand';src:url(data:font/woff;base64,{regular}) format('woff');font-weight:400;font-style:normal;font-display:swap}}
@font-face{{font-family:'Hand';src:url(data:font/woff;base64,{bold}) format('woff');font-weight:700;font-style:normal;font-display:swap}}
{css}
</style>
</head>
<body>
<header>
  <div class="brand"><h1>{heading}</h1><div class="sub" id="meta"></div></div>
  <nav>
    <button type="button" data-v="overview" class="on">Overview</button>
    <button type="button" data-v="reader">Reader</button>
    <button type="button" data-v="graph">Imports</button>
  </nav>
  <input id="q" placeholder="Search" autocomplete="off" spellcheck="false" aria-label="Search">
  <button type="button" id="theme" title="Switch theme">Light</button>
</header>
<div id="sr" role="listbox" aria-label="Search results"></div>
<main>
  <section id="overview" class="view on"><div id="tm"></div></section>
  <section id="reader" class="view"><div id="tree"></div><div id="center"></div><div id="right"></div></section>
  <section id="graph" class="view"></section>
</main>
<div id="fov" role="dialog" aria-label="Diagram focus">
  <div class="fbar">
    <span class="ft"></span>
    <button type="button" data-a="out" title="Zoom out">−</button>
    <span class="fz">100%</span>
    <button type="button" data-a="in" title="Zoom in">+</button>
    <button type="button" data-a="fit" title="Fit">Fit</button>
    <button type="button" data-a="close" title="Close">Close</button>
  </div>
  <div class="fst"><div class="fin"></div></div>
</div>
<noscript><p class="noscript">This reader runs in the browser, entirely from this file.</p></noscript>
<script id="payload" type="application/json">{_json(_payload(index))}</script>
<script id="srcb64" type="text/plain">{src_b64}</script>
<script>
{script}
</script>
</body>
</html>
"""

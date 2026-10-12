"""Build an offline HTML reader for a local tree or a GitHub repository."""

from __future__ import annotations

import sys
from pathlib import Path

from repo_reader.enrich import NullSummarizer, Summarizer, apply_summaries, summarizer_from_env
from repo_reader.fetch import acquire
from repo_reader.html.render import render_html
from repo_reader.model import RepoMeta
from repo_reader.scan import index_repository


def build_reader(
    source: str,
    output: str | Path = "reader.html",
    *,
    ref: str | None = None,
    depth: int = 1,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    theme: str = "dark",
    llm: bool = False,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    llm_api_key: str | None = None,
    max_files: int = 2000,
    max_file_bytes: int = 400_000,
    summarizer: Summarizer | None = None,
) -> Path:
    """Write a single HTML reader and return its path.

    ``source`` is a local directory or a GitHub URL (``owner/repo`` is fine).
    No network call is made when ``llm`` is false.
    """
    if theme not in {"dark", "light"}:
        raise SystemExit("Theme must be dark or light")
    destination = Path(output)
    with acquire(source, ref=ref, depth=depth) as checkout:
        meta = RepoMeta(
            name=checkout.name,
            url=checkout.url,
            ref=checkout.ref or ref or "",
            sha=checkout.sha,
        )
        print(f"reading {checkout.name}", file=sys.stderr)
        index = index_repository(
            checkout.root,
            meta,
            include=include,
            exclude=exclude,
            max_files=max_files,
            max_file_bytes=max_file_bytes,
        )
        if not index.files:
            raise SystemExit("No source files matched. Check --include and --exclude.")
        active = summarizer
        if active is None and llm:
            try:
                active = summarizer_from_env(base_url=llm_base_url, model=llm_model, api_key=llm_api_key)
            except RuntimeError as exc:
                print(f"warning: {exc}; writing the reader without summaries", file=sys.stderr)
                active = NullSummarizer()
        if active is not None and not isinstance(active, NullSummarizer):
            count = apply_summaries(index.files, active)
            print(f"summaries {count}", file=sys.stderr)
        html = render_html(index, theme=theme)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(html, encoding="utf-8")
    print(f"wrote {destination} ({len(index.files)} files)", file=sys.stderr)
    return destination

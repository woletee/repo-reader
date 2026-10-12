"""Command-line entry point."""

from __future__ import annotations

import argparse

from repo_reader import __version__
from repo_reader.build import build_reader


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="repo-reader",
        description="Turn a GitHub repository or a local tree into one offline HTML reader.",
    )
    p.add_argument("source", help="GitHub URL, owner/repo, or a local directory")
    p.add_argument("-o", "--output", default="reader.html", help="HTML file to write (default: reader.html)")
    p.add_argument("--ref", default=None, help="Branch, tag, or commit")
    p.add_argument("--depth", type=int, default=1, help="Clone depth. 1 is a shallow clone; 0 clones full history")
    p.add_argument("--include", action="append", default=None, metavar="GLOB", help="Only files matching this glob. Repeatable")
    p.add_argument("--exclude", action="append", default=None, metavar="GLOB", help="Skip files matching this glob. Repeatable")
    p.add_argument("--theme", choices=("dark", "light"), default="dark")
    p.add_argument("--llm", action="store_true", help="Add one-line summaries. Needs an API key; otherwise skipped")
    p.add_argument("--llm-base-url", default=None, help="Chat-completions base URL (default: OpenAI-compatible env or api.openai.com)")
    p.add_argument("--llm-model", default=None, help="Model name (default: gpt-4o-mini or REPO_READER_LLM_MODEL)")
    p.add_argument("--max-files", type=int, default=2000)
    p.add_argument("--version", action="version", version=f"repo-reader {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    build_reader(
        args.source,
        args.output,
        ref=args.ref,
        depth=args.depth,
        include=args.include,
        exclude=args.exclude,
        theme=args.theme,
        llm=args.llm,
        llm_base_url=args.llm_base_url,
        llm_model=args.llm_model,
        max_files=args.max_files,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

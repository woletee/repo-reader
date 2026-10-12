"""Minimal MCP server. Install with ``pip install repo-reader[mcp]``."""

from __future__ import annotations


def build_reader(repo_url: str, ref: str = "") -> str:
    """Build an offline HTML reader and return the output path.

    ``repo_url`` is a GitHub URL, ``owner/repo``, or a local directory.
    ``ref`` is an optional branch, tag, or commit.
    """
    from pathlib import Path

    from repo_reader.build import build_reader as _build

    path = _build(repo_url, ref=ref or None)
    return str(Path(path).resolve())


def make_server():
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError:
        try:
            from mcp.server.fastmcp import FastMCP as MCPServer
        except ImportError as exc:
            raise SystemExit("Install the mcp extra: pip install 'repo-reader[mcp]'") from exc
    server = MCPServer("repo-reader")
    server.tool()(build_reader)
    return server


def main() -> None:
    make_server().run()


if __name__ == "__main__":
    main()

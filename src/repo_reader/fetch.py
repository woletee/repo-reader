"""Open a local directory or a shallow GitHub clone."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

_REF = __import__("re").compile(r"^[A-Za-z0-9._/\-]+$")
_GITHUB = __import__("re").compile(
    r"^(?:https?://)?(?:www\.)?github\.com[:/](?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)
_SSH = __import__("re").compile(
    r"^git@github\.com:(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?$"
)
_SHORT = __import__("re").compile(r"^(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)$")


@dataclass
class Checkout:
    root: Path
    name: str
    url: str
    ref: str
    sha: str


def parse_github(source: str) -> tuple[str, str] | None:
    text = source.strip()
    match = _GITHUB.match(text) or _SSH.match(text) or _SHORT.match(text)
    if not match:
        return None
    return match.group("owner"), match.group("repo")


def _check_ref(ref: str) -> str:
    if not _REF.match(ref) or ref.startswith("-") or ".." in ref.split("/"):
        raise SystemExit(f"Ref is not a branch, tag, or commit: {ref}")
    return ref


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=False, capture_output=True, text=True)


def _git_sha(root: Path) -> str:
    result = _run(["git", "-C", str(root), "rev-parse", "HEAD"])
    return result.stdout.strip() if result.returncode == 0 else ""


def _fail(action: str, result: subprocess.CompletedProcess[str]) -> None:
    detail = (result.stderr or result.stdout or "").strip().splitlines()
    tail = detail[-1] if detail else f"exit {result.returncode}"
    raise SystemExit(f"{action} failed: {tail}")


def _clone(url: str, dest: Path, ref: str | None, depth: int) -> None:
    if ref:
        ref = _check_ref(ref)
        cmd = ["git", "clone"]
        if depth > 0:
            cmd += ["--depth", str(depth)]
        cmd += ["--branch", ref, url, str(dest)]
        result = _run(cmd)
        if result.returncode == 0:
            return
        # A commit sha is not a branch. Clone the default branch, then fetch it.
        if dest.exists():
            shutil.rmtree(dest)
        cmd = ["git", "clone"]
        if depth > 0:
            cmd += ["--depth", "1"]
        cmd += [url, str(dest)]
        base = _run(cmd)
        if base.returncode != 0:
            _fail("Clone", base)
        fetch = ["git", "-C", str(dest), "fetch"]
        if depth > 0:
            fetch += ["--depth", str(max(depth, 1))]
        fetch += ["origin", ref]
        fetched = _run(fetch)
        if fetched.returncode != 0:
            _fail("Fetch ref", fetched)
        checked = _run(["git", "-C", str(dest), "checkout", "--detach", ref])
        if checked.returncode != 0:
            _fail("Checkout", checked)
        return
    cmd = ["git", "clone"]
    if depth > 0:
        cmd += ["--depth", str(depth)]
    cmd += [url, str(dest)]
    result = _run(cmd)
    if result.returncode != 0:
        _fail("Clone", result)


@contextmanager
def acquire(source: str, ref: str | None = None, depth: int = 1) -> Iterator[Checkout]:
    """Yield a checkout. Clones are deleted when the context exits."""
    local = Path(source).expanduser()
    if local.exists():
        if not local.is_dir():
            raise SystemExit(f"Not a directory: {source}")
        root = local.resolve()
        yield Checkout(root=root, name=root.name, url="", ref=ref or "", sha=_git_sha(root))
        return
    parsed = parse_github(source)
    if parsed is None:
        raise SystemExit(f"Not a local directory or GitHub repo: {source}")
    owner, repo = parsed
    url = f"https://github.com/{owner}/{repo}"
    if ref:
        _check_ref(ref)
    tmp = Path(tempfile.mkdtemp(prefix="repo-reader-"))
    try:
        _clone(url, tmp, ref, depth)
        sha = _git_sha(tmp)
        yield Checkout(root=tmp, name=repo, url=url, ref=ref or "", sha=sha)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

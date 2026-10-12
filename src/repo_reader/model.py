"""Shared records for a repository index."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Symbol:
    name: str
    kind: str  # class, method, function, heading
    lineno: int
    end_lineno: int = 0
    signature: str = ""
    docstring: str = ""
    bases: list[str] = field(default_factory=list)
    parent: str | None = None


@dataclass
class ImportRef:
    module: str
    names: list[str] = field(default_factory=list)
    lineno: int = 0
    level: int = 0
    internal: bool = False
    target: str | None = None
    # (imported name, file path) when a name is itself a submodule
    name_targets: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class CallSite:
    caller: str
    callee: str
    lineno: int


@dataclass
class DiagramNode:
    id: str
    label: str
    sublabel: str = ""
    lineno: int = 0
    kind: str = "op"  # input, op, class, func, external


@dataclass
class DiagramEdge:
    src: str
    dst: str
    kind: str = "flow"


@dataclass
class Diagram:
    title: str
    kind: str
    lineno: int = 0
    caption: str = ""
    nodes: list[DiagramNode] = field(default_factory=list)
    edges: list[DiagramEdge] = field(default_factory=list)
    svg: str = ""


@dataclass
class FileRecord:
    path: str
    module: str = ""
    package: str = ""
    language: str = "text"
    docstring: str = ""
    summary: str = ""
    loc: int = 0
    symbols: list[Symbol] = field(default_factory=list)
    imports: list[ImportRef] = field(default_factory=list)
    calls: list[CallSite] = field(default_factory=list)
    flows: list[Diagram] = field(default_factory=list)
    diagrams: list[Diagram] = field(default_factory=list)
    source: str = ""
    parse_error: str = ""


@dataclass
class Package:
    id: str
    name: str
    files: list[str]


@dataclass
class RepoMeta:
    name: str
    url: str = ""
    ref: str = ""
    sha: str = ""
    omitted: int = 0


@dataclass
class RepoIndex:
    meta: RepoMeta
    files: list[FileRecord]
    packages: list[Package]

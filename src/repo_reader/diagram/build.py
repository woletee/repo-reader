"""Turn extracted symbols, calls, and flows into rendered diagrams."""

from __future__ import annotations

from repo_reader.diagram.svg import render_svg
from repo_reader.model import CallSite, Diagram, DiagramEdge, DiagramNode, FileRecord, Symbol


def _hierarchy(symbols: list[Symbol]) -> Diagram | None:
    classes = [symbol for symbol in symbols if symbol.kind == "class"]
    if not classes:
        return None
    local = {symbol.name: symbol for symbol in classes}
    nodes: list[DiagramNode] = []
    edges: list[DiagramEdge] = []
    seen = set()
    for symbol in classes:
        nodes.append(DiagramNode(f"c:{symbol.name}", symbol.name, "", symbol.lineno, "class"))
        seen.add(symbol.name)
        for base in symbol.bases:
            short = base.split(".")[-1]
            if not short or short == "object":
                continue
            if short in local:
                edges.append(DiagramEdge(f"c:{short}", f"c:{symbol.name}", "inherit"))
                continue
            ident = f"e:{short}"
            if short not in seen:
                nodes.append(DiagramNode(ident, short, base if base != short else "", 0, "external"))
                seen.add(short)
            edges.append(DiagramEdge(ident, f"c:{symbol.name}", "inherit"))
    if not edges:
        return None
    return Diagram(title="Classes", kind="hierarchy", lineno=classes[0].lineno, caption="inherits", nodes=nodes, edges=edges)


def _symbol_lines(symbols: list[Symbol]) -> dict[str, tuple[int, str]]:
    found: dict[str, tuple[int, str]] = {}
    for symbol in symbols:
        if symbol.kind == "method" and symbol.parent:
            found[f"{symbol.parent}.{symbol.name}"] = (symbol.lineno, "func")
        elif symbol.kind == "class":
            found[symbol.name] = (symbol.lineno, "class")
        elif symbol.kind == "function":
            found[symbol.name] = (symbol.lineno, "func")
    return found


def _call_diagram(calls: list[CallSite], symbols: list[Symbol], flows: list[Diagram]) -> Diagram | None:
    flow_classes = {diagram.title for diagram in flows}
    lines = _symbol_lines(symbols)
    kept: list[CallSite] = []
    for site in calls:
        if site.caller == site.callee:
            continue
        caller_cls = site.caller.split(".", 1)[0] if "." in site.caller else ""
        callee_cls = site.callee.split(".", 1)[0] if "." in site.callee else ""
        if caller_cls and caller_cls == callee_cls and caller_cls in flow_classes:
            continue
        if site.callee not in lines and site.caller not in lines:
            continue
        kept.append(site)
    if not kept:
        return None
    degree: dict[str, int] = {}
    for site in kept:
        degree[site.caller] = degree.get(site.caller, 0) + 1
        degree[site.callee] = degree.get(site.callee, 0) + 1
    if len(degree) > 20:
        ranked = sorted(degree, key=lambda name: (-degree[name], name))[:20]
        allow = set(ranked)
        kept = [site for site in kept if site.caller in allow and site.callee in allow]
        degree = {name: degree[name] for name in allow}
    if not kept:
        return None
    nodes = []
    for name in sorted(degree):
        lineno, kind = lines.get(name, (0, "func"))
        label = name.split(".", 1)[1] if "." in name else name
        sub = name.split(".", 1)[0] if "." in name else ""
        if kind == "class":
            sub = ""
        nodes.append(DiagramNode(f"f:{name}", label, sub, lineno, kind))
    edges = [DiagramEdge(f"f:{site.caller}", f"f:{site.callee}", "call") for site in kept]
    # Drop duplicate edges.
    unique: list[DiagramEdge] = []
    seen = set()
    for edge in edges:
        key = (edge.src, edge.dst)
        if key in seen or edge.src == edge.dst:
            continue
        seen.add(key)
        unique.append(edge)
    if not unique:
        return None
    return Diagram(title="Calls", kind="calls", caption="inside this file", nodes=nodes, edges=unique)


def diagrams_for(record: FileRecord) -> list[Diagram]:
    diagrams: list[Diagram] = []
    for flow in record.flows:
        svg = render_svg(flow)
        if svg:
            flow.svg = svg
            diagrams.append(flow)
    hierarchy = _hierarchy(record.symbols)
    if hierarchy:
        hierarchy.svg = render_svg(hierarchy)
        if hierarchy.svg:
            diagrams.append(hierarchy)
    calls = _call_diagram(record.calls, record.symbols, record.flows)
    if calls:
        calls.svg = render_svg(calls)
        if calls.svg:
            diagrams.append(calls)
    return diagrams

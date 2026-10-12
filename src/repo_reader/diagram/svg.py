"""Lay out a diagram and paint it as hand-drawn SVG."""

from __future__ import annotations

from html import escape

from repo_reader.diagram.rough import arrow_head, rough_curve, rough_rect, seed_for
from repo_reader.model import Diagram, DiagramEdge, DiagramNode


def _display(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def layout(diagram: Diagram) -> tuple[dict[str, tuple[float, float, float, float]], float, float]:
    """Return node boxes ``(x, y, w, h)`` plus the canvas size.

    Ranks follow the longest path so a pipeline reads top to bottom.
    """
    nodes = {node.id: node for node in diagram.nodes}
    children: dict[str, list[str]] = {ident: [] for ident in nodes}
    for edge in diagram.edges:
        if edge.src in children and edge.dst in nodes:
            children[edge.src].append(edge.dst)

    white, gray, black = 0, 1, 2
    color = {ident: white for ident in nodes}
    tree_parents: dict[str, list[str]] = {ident: [] for ident in nodes}

    def walk(ident: str) -> None:
        color[ident] = gray
        for dest in children[ident]:
            if color[dest] == white:
                tree_parents[dest].append(ident)
                walk(dest)
            elif color[dest] == black:
                tree_parents[dest].append(ident)
        color[ident] = black

    for ident in nodes:
        if color[ident] == white:
            walk(ident)

    rank: dict[str, int] = {}

    def rank_of(ident: str, stack: set[str]) -> int:
        if ident in rank:
            return rank[ident]
        if ident in stack:
            return 0
        stack.add(ident)
        parents = tree_parents[ident]
        rank[ident] = 0 if not parents else 1 + max(rank_of(parent, stack) for parent in parents)
        stack.remove(ident)
        return rank[ident]

    for ident in nodes:
        rank_of(ident, set())

    rows: dict[int, list[str]] = {}
    for ident, level in rank.items():
        rows.setdefault(level, []).append(ident)

    ordered: dict[int, list[str]] = {}
    for level in sorted(rows):
        row = rows[level]
        if level == 0:
            ordered[level] = sorted(row, key=lambda ident: nodes[ident].label)
            continue

        def bary(ident: str) -> float:
            indexes = []
            for parent in tree_parents[ident]:
                parent_row = ordered.get(rank[parent], [])
                if parent in parent_row:
                    indexes.append(parent_row.index(parent))
            return sum(indexes) / len(indexes) if indexes else 0.0

        ordered[level] = sorted(row, key=lambda ident: (bary(ident), nodes[ident].label))

    def box_width(node: DiagramNode) -> float:
        chars = max(len(_display(node.label, 22)), int(len(_display(node.sublabel, 28)) * 0.72))
        return float(max(128, min(240, 40 + chars * 9)))

    gap_x, gap_y, node_h, margin = 32.0, 52.0, 56.0, 28.0
    row_widths = {
        level: sum(box_width(nodes[ident]) for ident in row) + gap_x * max(0, len(row) - 1)
        for level, row in ordered.items()
    }
    width = max(row_widths.values(), default=160.0)
    placed: dict[str, tuple[float, float, float, float]] = {}
    y = margin
    for level in sorted(ordered):
        row = ordered[level]
        total = row_widths[level]
        x = margin + (width - total) / 2
        for ident in row:
            w = box_width(nodes[ident])
            placed[ident] = (x, y, w, node_h)
            x += w + gap_x
        y += node_h + gap_y
    height = max(margin * 2, y - gap_y + margin)
    return placed, width + margin * 2, height


def _endpoints(
    src: tuple[float, float, float, float], dst: tuple[float, float, float, float]
) -> tuple[float, float, float, float]:
    x1, y1, w1, h1 = src
    x2, y2, w2, h2 = dst
    if y2 >= y1 + h1 - 8:
        return x1 + w1 / 2, y1 + h1, x2 + w2 / 2, y2
    if x2 >= x1 + w1:
        return x1 + w1, y1 + h1 / 2, x2, y2 + h2 / 2
    if x1 >= x2 + w2:
        return x1, y1 + h1 / 2, x2 + w2, y2 + h2 / 2
    return x1 + w1 / 2, y1 + h1, x2 + w2 / 2, y2


def render_svg(diagram: Diagram) -> str:
    if not diagram.nodes or not diagram.edges:
        return ""
    placed, width, height = layout(diagram)
    parts = [
        (
            f'<svg class="diagram" viewBox="0 0 {width:.0f} {height:.0f}" '
            f'width="{width:.0f}" height="{height:.0f}" role="img">'
        ),
        f"<title>{escape(diagram.title)}</title>",
    ]
    for edge in diagram.edges:
        if edge.src not in placed or edge.dst not in placed:
            continue
        x1, y1, x2, y2 = _endpoints(placed[edge.src], placed[edge.dst])
        seed = seed_for(edge.src + "->" + edge.dst)
        parts.append(f'<path d="{rough_curve(x1, y1, x2, y2, seed)}" class="edge"/>')
        parts.append(f'<path d="{arrow_head(x2, y2, x2 - x1, y2 - y1)}" class="arrow"/>')
    for node in diagram.nodes:
        if node.id not in placed:
            continue
        x, y, w, h = placed[node.id]
        seed = seed_for(node.id + node.label)
        fill = rough_rect(x, y, w, h, seed, 1.5)
        stroke = rough_rect(x, y, w, h, seed + 17, 2.1)
        line_attr = f' data-line="{node.lineno}"' if node.lineno else ""
        title = escape(node.label if not node.sublabel else f"{node.label} · {node.sublabel}")
        parts.append(f'<g class="node {escape(node.kind)}"{line_attr}>')
        parts.append(f"<title>{title}</title>")
        parts.append(f'<path d="{fill}" class="fill"/>')
        parts.append(f'<path d="{stroke}" class="stroke"/>')
        label = escape(_display(node.label, 22))
        sub = escape(_display(node.sublabel, 28))
        cx, cy = x + w / 2, y + h / 2
        if sub:
            parts.append(f'<text class="nl" x="{cx:.1f}" y="{cy - 6:.1f}" text-anchor="middle">{label}</text>')
            parts.append(f'<text class="ns" x="{cx:.1f}" y="{cy + 14:.1f}" text-anchor="middle">{sub}</text>')
        else:
            parts.append(f'<text class="nl" x="{cx:.1f}" y="{cy + 5:.1f}" text-anchor="middle">{label}</text>')
        parts.append("</g>")
    parts.append("</svg>")
    return "".join(parts)

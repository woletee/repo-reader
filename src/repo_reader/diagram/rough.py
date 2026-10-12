"""Hand-drawn SVG paths.

Independent seeded wobble (jittered edges, quadratic segments, a second
lighter stroke). The look is in the same family as rough.js (MIT); this
file is not a copy of that library.
"""

from __future__ import annotations


class Rng:
    def __init__(self, seed: int) -> None:
        self.s = (seed & 0xFFFFFFFF) or 1

    def __call__(self) -> float:
        self.s = (1664525 * self.s + 1013904223) & 0xFFFFFFFF
        return self.s / 4294967296


def seed_for(text: str) -> int:
    h = 2166136261
    for ch in text:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h or 1


def _quad(points: list[tuple[float, float]]) -> str:
    def mid(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    start = mid(points[-1], points[0])
    parts = [f"M{start[0]:.1f} {start[1]:.1f}"]
    for i, point in enumerate(points):
        nxt = points[(i + 1) % len(points)]
        m = mid(point, nxt)
        parts.append(f"Q{point[0]:.1f} {point[1]:.1f} {m[0]:.1f} {m[1]:.1f}")
    parts.append("Z")
    return " ".join(parts)


def rough_rect(x: float, y: float, w: float, h: float, seed: int, wobble: float = 1.7) -> str:
    rng = Rng(seed)
    pts: list[tuple[float, float]] = []

    def edge(x1: float, y1: float, x2: float, y2: float) -> None:
        length = max(1.0, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
        steps = max(2, int(length / 46))
        for i in range(steps):
            t = i / steps
            jx = (rng() - 0.5) * wobble * 2
            jy = (rng() - 0.5) * wobble * 2
            pts.append((x1 + (x2 - x1) * t + jx, y1 + (y2 - y1) * t + jy))

    edge(x, y, x + w, y)
    edge(x + w, y, x + w, y + h)
    edge(x + w, y + h, x, y + h)
    edge(x, y + h, x, y)
    return _quad(pts)


def rough_curve(x1: float, y1: float, x2: float, y2: float, seed: int) -> str:
    rng = Rng(seed)
    dx, dy = x2 - x1, y2 - y1
    if abs(dy) >= abs(dx):
        c1x = x1 + (rng() - 0.5) * 10
        c1y = y1 + dy * 0.45
        c2x = x2 + (rng() - 0.5) * 10
        c2y = y2 - dy * 0.35
    else:
        c1x = x1 + dx * 0.4
        c1y = y1 + (rng() - 0.5) * 14
        c2x = x1 + dx * 0.65
        c2y = y2 + (rng() - 0.5) * 14
    return f"M{x1:.1f} {y1:.1f} C{c1x:.1f} {c1y:.1f} {c2x:.1f} {c2y:.1f} {x2:.1f} {y2:.1f}"


def arrow_head(x: float, y: float, dx: float, dy: float) -> str:
    length = (dx * dx + dy * dy) ** 0.5 or 1.0
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    bx, by = x - ux * 9, y - uy * 9
    left = (bx + px * 5, by + py * 5)
    right = (bx - px * 5, by - py * 5)
    return f"M{left[0]:.1f} {left[1]:.1f} L{x:.1f} {y:.1f} L{right[0]:.1f} {right[1]:.1f}"

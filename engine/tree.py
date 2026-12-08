"""A seeded, deterministic bonsai skeleton in the informal-upright (moyogi) style.

The tree lives in a 200 x 200 box: the pot sits at the bottom, the trunk rises
from (100, 160) in a gentle S-curve, and branches alternate left and right,
each ending in a cloud-like foliage pad made of overlapping blobs.

Every blob carries a `rank` in [0, 1). A blob keeps its leaves while
rank < foliage, so as usage climbs the canopy thins out blob by blob, always in
the same order for the same seed: the tree never reshuffles itself.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Tuple

Point = Tuple[float, float]

WIDTH = 200.0
HEIGHT = 200.0
BASE: Point = (100.0, 160.0)


@dataclass(frozen=True)
class Blob:
    x: float
    y: float
    r: float
    rank: float


@dataclass(frozen=True)
class Pad:
    cx: float
    cy: float
    rx: float
    ry: float
    blobs: Tuple[Blob, ...]


@dataclass(frozen=True)
class Limb:
    """A tapered stroke: the trunk or a branch."""
    points: Tuple[Point, ...]
    width_start: float
    width_end: float


@dataclass(frozen=True)
class Bonsai:
    seed: int
    trunk: Limb
    branches: Tuple[Limb, ...]
    pads: Tuple[Pad, ...]
    roots: Tuple[Limb, ...] = field(default_factory=tuple)

    def blobs(self) -> List[Blob]:
        return [b for pad in self.pads for b in pad.blobs]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _trunk_points(rng: random.Random, steps: int = 14) -> List[Point]:
    amp = rng.uniform(11, 17)
    phase = rng.uniform(-0.6, 0.6)
    lean = rng.choice([-1, 1]) * rng.uniform(2, 7)
    top = rng.uniform(52, 60)
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = BASE[0] + amp * math.sin(t * math.pi * 1.6 + phase) * (1 - 0.35 * t) + lean * t
        y = _lerp(BASE[1], top, t)
        pts.append((round(x, 2), round(y, 2)))
    # keep the base centred in the pot
    dx = BASE[0] - pts[0][0]
    return [(round(x + dx * (1 - i / steps), 2), y) for i, (x, y) in enumerate(pts)]


def point_on(points: List[Point], t: float) -> Point:
    """Point at fraction t along a polyline (by index, which is even enough here)."""
    t = max(0.0, min(1.0, t))
    f = t * (len(points) - 1)
    i = min(int(f), len(points) - 2)
    u = f - i
    (x0, y0), (x1, y1) = points[i], points[i + 1]
    return _lerp(x0, x1, u), _lerp(y0, y1, u)


def _pad(rng: random.Random, cx: float, cy: float, rx: float) -> Pad:
    ry = rx * rng.uniform(0.42, 0.52)
    count = max(5, int(rx / 3.2))
    blobs = []
    for k in range(count):
        # spread blobs across the pad, denser in the middle, flatter underneath
        a = (k / count) * math.tau + rng.uniform(-0.3, 0.3)
        d = rng.uniform(0.15, 0.85)
        x = cx + math.cos(a) * rx * d * 0.85
        y = cy + math.sin(a) * ry * d * 0.7 - ry * 0.15
        r = rng.uniform(0.38, 0.55) * ry * 1.6
        blobs.append(Blob(round(x, 2), round(y, 2), round(r, 2), round(rng.random(), 4)))
    # a solid core so a full pad never shows holes
    blobs.append(Blob(round(cx, 2), round(cy, 2), round(ry * 0.95, 2), round(rng.random(), 4)))
    return Pad(round(cx, 2), round(cy, 2), round(rx, 2), round(ry, 2), tuple(blobs))


def _branch(rng: random.Random, start: Point, side: int, height_t: float) -> Tuple[Limb, Point]:
    length = _lerp(52, 24, height_t) * rng.uniform(0.85, 1.1)
    rise = _lerp(-4, 10, height_t) + rng.uniform(-3, 3)    # low branches droop a little
    sx, sy = start
    ex, ey = sx + side * length, sy - rise
    mid = (sx + side * length * 0.5, sy - rise * 0.2 - rng.uniform(2, 6))
    pts = []
    for i in range(7):
        t = i / 6 * 0.82                # stop inside the pad so no tip pokes out
        # quadratic bezier start → mid → end
        x = (1 - t) ** 2 * sx + 2 * (1 - t) * t * mid[0] + t * t * ex
        y = (1 - t) ** 2 * sy + 2 * (1 - t) * t * mid[1] + t * t * ey
        pts.append((round(x, 2), round(y, 2)))
    width = _lerp(6.5, 3.0, height_t)
    return Limb(tuple(pts), round(width, 2), round(width * 0.35, 2)), (ex, ey)


def _roots(rng: random.Random) -> Tuple[Limb, ...]:
    roots = []
    for side in (-1, 1):
        sx, sy = BASE[0] + side * 5, BASE[1] - 4
        length = rng.uniform(14, 20)
        pts = [(round(sx + side * length * t, 2), round(sy + 4 * t * t, 2)) for t in (0, 0.5, 1)]
        roots.append(Limb(tuple(pts), 6.0, 1.5))
    return tuple(roots)


def generate(seed: int = 7) -> Bonsai:
    rng = random.Random(seed)
    trunk_pts = _trunk_points(rng)
    trunk = Limb(tuple(trunk_pts), 17.0, 5.0)

    branches: List[Limb] = []
    pads: List[Pad] = []
    heights = [0.34, 0.47, 0.6, 0.72, 0.83]
    side = rng.choice([-1, 1])
    for h in heights:
        h_jit = h + rng.uniform(-0.03, 0.03)
        start = point_on(trunk_pts, h_jit)
        limb, end = _branch(rng, start, side, h_jit)
        branches.append(limb)
        rx = _lerp(30, 19, h_jit) * rng.uniform(0.9, 1.1)
        pads.append(_pad(rng, end[0], end[1] - 4, rx))
        side = -side

    apex = trunk_pts[-1]
    pads.append(_pad(rng, apex[0], apex[1] - 6, rng.uniform(22, 27)))
    return Bonsai(seed, trunk, tuple(branches), tuple(pads), _roots(rng))


def taper_polygon(limb: Limb) -> List[Point]:
    """Outline of a tapered stroke, for a filled SVG path."""
    pts = limb.points
    n = len(pts)
    left: List[Point] = []
    right: List[Point] = []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        w = _lerp(limb.width_start, limb.width_end, i / (n - 1)) / 2
        left.append((round(x + nx * w, 2), round(y + ny * w, 2)))
        right.append((round(x - nx * w, 2), round(y - ny * w, 2)))
    return left + right[::-1]

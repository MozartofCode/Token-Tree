"""Draw the bonsai as SVG: a small still icon for the band, a larger animated card for the pane."""
from __future__ import annotations

import math
import random
from xml.sax.saxutils import escape
from typing import Iterable, List

from .health import Health, mix, shade
from .tree import Bonsai, Limb, Point, taper_polygon

SVG_LIMIT = 131072  # the app's cap on one Svg element's source

SKY = {
    "spring": ("#eef8ec", "#fdf3f6"),
    "summer": ("#e6f2fb", "#f3f9ee"),
    "autumn": ("#fbf1e2", "#fbe8d6"),
    "late_autumn": ("#f6e7da", "#efe1d6"),
    "winter": ("#e9eef4", "#f7f9fb"),
}


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _path(points: Iterable[Point], close: bool = True) -> str:
    pts = list(points)
    d = "M" + " L".join(f"{_f(x)},{_f(y)}" for x, y in pts)
    return d + ("Z" if close else "")


def _smooth_path(points: List[Point]) -> str:
    """Closed path through points with quadratic smoothing between midpoints."""
    n = len(points)
    mids = [((points[i][0] + points[(i + 1) % n][0]) / 2,
             (points[i][1] + points[(i + 1) % n][1]) / 2) for i in range(n)]
    d = f"M{_f(mids[-1][0])},{_f(mids[-1][1])}"
    for i in range(n):
        d += f" Q{_f(points[i][0])},{_f(points[i][1])} {_f(mids[i][0])},{_f(mids[i][1])}"
    return d + "Z"


def _limb(limb: Limb, fill: str) -> str:
    return f'<path d="{_smooth_path(taper_polygon(limb))}" fill="{fill}"/>'


def _bark(limb: Limb, color: str) -> str:
    """A thin darker line down one side of the trunk, for a little texture."""
    pts = [(x + limb.width_start * 0.12, y) for x, y in limb.points[1:-2]]
    return (f'<path d="{_path(pts, close=False)}" fill="none" stroke="{color}" '
            f'stroke-width="1.2" stroke-linecap="round" opacity=".45"/>')


def _pot(h: Health) -> str:
    p = h.palette
    return (
        '<ellipse cx="100" cy="188" rx="58" ry="5" fill="#000" opacity=".10"/>'
        f'<path d="M58,165 L142,165 L134,184 L66,184Z" fill="{p.pot}"/>'
        f'<path d="M66,184 L134,184 L132,187 L68,187Z" fill="{p.pot_dark}"/>'
        f'<rect x="52" y="159" width="96" height="8" rx="2.5" fill="{shade(p.pot, 0.12)}"/>'
        f'<rect x="72" y="186" width="9" height="4" rx="1" fill="{p.pot_dark}"/>'
        f'<rect x="119" y="186" width="9" height="4" rx="1" fill="{p.pot_dark}"/>'
        f'<ellipse cx="100" cy="160" rx="44" ry="3.2" fill="{p.soil}"/>'
        f'<path d="M63,170 L137,170" stroke="{shade(p.pot, 0.25)}" stroke-width="1" opacity=".5"/>'
    )


def _moss(h: Health, rng: random.Random) -> str:
    if h.season == "winter":
        color = "#ffffff"
    else:
        color = mix("#6aa84f", h.palette.leaf, 0.4)
    out = []
    for _ in range(9):
        x = rng.uniform(64, 136)
        out.append(f'<ellipse cx="{_f(x)}" cy="{_f(159.5 + rng.uniform(-0.6, 0.6))}" '
                   f'rx="{_f(rng.uniform(3, 7))}" ry="1.6" fill="{color}" opacity=".9"/>')
    return "".join(out)


def _twigs(tree: Bonsai, color: str, rng: random.Random) -> str:
    """Forked branchlets inside every pad: hidden under foliage, revealed as leaves fall."""
    out = []
    for pad in tree.pads:
        side = 0 if abs(pad.cx - 100) < 12 else (1 if pad.cx > 100 else -1)
        base = -math.pi / 2 + side * 0.9            # point up and outward
        for k in range(4):
            a = base + (k - 1.5) * 0.55 + rng.uniform(-0.15, 0.15)
            a = max(-math.pi + 0.25, min(-0.25, a))  # twigs always reach upward
            ca, sa = math.cos(a), math.sin(a)
            # stay inside the pad's ellipse so a full canopy hides every twig
            reach = 0.88 / math.hypot(ca / pad.rx, sa / (pad.ry * 1.4))
            length = reach * rng.uniform(0.7, 1.0)
            x0, y0 = pad.cx - side * pad.rx * 0.15, pad.cy + pad.ry * 0.3
            x1, y1 = x0 + ca * length, y0 + sa * length
            fx, fy = x0 + ca * length * 0.55, y0 + sa * length * 0.55
            fa = a + rng.choice([-1, 1]) * 0.6
            x2, y2 = fx + math.cos(fa) * length * 0.38, fy + math.sin(fa) * length * 0.38
            out.append(f'<path d="M{_f(x0)},{_f(y0)} Q{_f((x0 + x1) / 2 + sa * 2)},'
                       f'{_f((y0 + y1) / 2 - ca * 2)} {_f(x1)},{_f(y1)}" stroke-width="1.5"/>')
            out.append(f'<path d="M{_f(fx)},{_f(fy)} L{_f(x2)},{_f(y2)}" stroke-width=".9"/>')
    return (f'<g stroke="{color}" fill="none" stroke-linecap="round">'
            f'{"".join(out)}</g>')


def _foliage(tree: Bonsai, h: Health, detail: bool) -> str:
    p = h.palette
    under, main, top = [], [], []
    highlight = shade(p.leaf, 0.22)
    for pad in tree.pads:
        for b in pad.blobs:
            if b.rank >= h.foliage:
                continue
            under.append(f'<circle cx="{_f(b.x)}" cy="{_f(b.y + 2.2)}" r="{_f(b.r)}"/>')
            main.append(f'<circle cx="{_f(b.x)}" cy="{_f(b.y)}" r="{_f(b.r)}"/>')
            if detail:
                top.append(f'<circle cx="{_f(b.x - b.r * 0.3)}" cy="{_f(b.y - b.r * 0.35)}" '
                           f'r="{_f(b.r * 0.45)}"/>')
    if not main:
        return ""
    out = f'<g fill="{p.leaf_dark}">{"".join(under)}</g><g fill="{p.leaf}">{"".join(main)}</g>'
    if top:
        out += f'<g fill="{highlight}" opacity=".55">{"".join(top)}</g>'
    return out


def _blossoms(tree: Bonsai, h: Health, rng: random.Random) -> str:
    if h.blossoms <= 0:
        return ""
    blobs = sorted(tree.blobs(), key=lambda b: b.rank)[: h.blossoms * 2]
    rng.shuffle(blobs)
    out = []
    for b in blobs[: h.blossoms]:
        x, y = b.x + rng.uniform(-b.r, b.r) * 0.5, b.y - b.r * 0.4
        petals = "".join(
            f'<circle cx="{_f(x + math.cos(i * 1.2566) * 1.6)}" cy="{_f(y + math.sin(i * 1.2566) * 1.6)}" r="1.3"/>'
            for i in range(5))
        out.append(f'<g fill="{h.palette.blossom}">{petals}</g>'
                   f'<circle cx="{_f(x)}" cy="{_f(y)}" r=".8" fill="#f7d26b"/>')
    return "".join(out)


def _falling_leaves(tree: Bonsai, h: Health, rng: random.Random) -> str:
    if h.falling <= 0:
        return ""
    out = []
    for i in range(h.falling):
        pad = tree.pads[i % len(tree.pads)]
        x = pad.cx + rng.uniform(-pad.rx, pad.rx) * 0.7
        y = pad.cy + pad.ry * 0.5
        drift = rng.choice([-1, 1]) * rng.uniform(8, 18)
        fall = 158 - y
        dur = rng.uniform(5.5, 8.5)
        begin = -rng.uniform(0, dur)
        color = mix(h.palette.leaf, "#c8642f", rng.uniform(0, 0.5))
        out.append(
            f'<g transform="translate({_f(x)},{_f(y)})"><g>'
            f'<path d="M0,-2.4 Q2.2,0 0,2.4 Q-2.2,0 0,-2.4Z" fill="{color}"/>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0,0; {_f(drift * 0.6)},{_f(fall * 0.45)}; {_f(-drift * 0.3)},{_f(fall * 0.75)}; {_f(drift)},{_f(fall)}" '
            f'dur="{_f(dur)}s" begin="{_f(begin)}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="rotate" additive="sum" '
            f'values="0;160;320;420" dur="{_f(dur)}s" begin="{_f(begin)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" '
            f'dur="{_f(dur)}s" begin="{_f(begin)}s" repeatCount="indefinite"/>'
            f'</g></g>')
    return "".join(out)


def _snow(tree: Bonsai, rng: random.Random, animate: bool) -> str:
    caps = []
    for pad in tree.pads:
        caps.append(f'<ellipse cx="{_f(pad.cx)}" cy="{_f(pad.cy - 1)}" rx="{_f(pad.rx * 0.5)}" '
                    f'ry="1.8" fill="#ffffff"/>')
    for limb in tree.branches:
        mid = limb.points[len(limb.points) // 2]
        caps.append(f'<ellipse cx="{_f(mid[0])}" cy="{_f(mid[1] - 2)}" rx="7" ry="1.5" fill="#ffffff"/>')
    out = "".join(caps)
    if animate:
        flakes = []
        for _ in range(14):
            x = rng.uniform(15, 185)
            dur = rng.uniform(7, 12)
            begin = -rng.uniform(0, dur)
            flakes.append(
                f'<circle cx="{_f(x)}" cy="-4" r="{_f(rng.uniform(0.9, 1.8))}" fill="#ffffff" opacity=".9">'
                f'<animate attributeName="cy" values="-4;190" dur="{_f(dur)}s" begin="{_f(begin)}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cx" values="{_f(x)};{_f(x + rng.uniform(-10, 10))};{_f(x)}" '
                f'dur="{_f(dur)}s" begin="{_f(begin)}s" repeatCount="indefinite"/></circle>')
        out += "".join(flakes)
    return out


def _bloom_burst(tree: Bonsai, h: Health, rng: random.Random) -> str:
    """A one-time shower of petals after the limit resets."""
    out = []
    for i in range(18):
        pad = tree.pads[i % len(tree.pads)]
        x = pad.cx + rng.uniform(-pad.rx, pad.rx) * 0.8
        y = pad.cy
        dur = rng.uniform(2.5, 4)
        out.append(
            f'<circle cx="{_f(x)}" cy="{_f(y)}" r="1.6" fill="{h.palette.blossom}" opacity="0">'
            f'<animate attributeName="cy" values="{_f(y)};{_f(y + rng.uniform(40, 90))}" dur="{_f(dur)}s" '
            f'begin="{_f(rng.uniform(0, 1.2))}s" fill="freeze"/>'
            f'<animate attributeName="opacity" values="0;1;0" dur="{_f(dur)}s" '
            f'begin="{_f(rng.uniform(0, 1.2))}s" fill="freeze"/></circle>')
    return "".join(out)


def render(tree: Bonsai, h: Health, size: str = "pane", celebrate: bool = False,
           title: str = "") -> str:
    """size='pane': animated card with sky; size='band': small still icon, transparent."""
    is_pane = size == "pane"
    rng = random.Random(tree.seed * 7919 + int(h.percent))
    p = h.palette
    parts: List[str] = []

    if is_pane:
        top, bottom = SKY[h.season]
        parts.append(
            f'<defs><linearGradient id="tt-sky-{h.season}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/>'
            '</linearGradient></defs>'
            f'<rect x="0" y="0" width="200" height="200" rx="14" fill="url(#tt-sky-{h.season})"/>')
        if h.season in ("spring", "summer"):
            parts.append('<circle cx="166" cy="34" r="12" fill="#ffe7a3" opacity=".7"/>')

    parts.append(_pot(h))
    for root in tree.roots:
        parts.append(_limb(root, p.trunk))
    parts.append(_twigs(tree, p.trunk_dark if h.foliage < 1 else p.trunk, rng))
    for branch in tree.branches:
        parts.append(_limb(branch, p.trunk))
    parts.append(_limb(tree.trunk, p.trunk))
    if is_pane:
        parts.append(_bark(tree.trunk, p.trunk_dark))
    parts.append(_moss(h, rng))
    parts.append(_foliage(tree, h, detail=is_pane))
    parts.append(_blossoms(tree, h, rng))
    if h.snow:
        parts.append(_snow(tree, rng, animate=is_pane))
    if is_pane:
        parts.append(_falling_leaves(tree, h, rng))
        if celebrate:
            parts.append(_bloom_burst(tree, h, rng))

    # the band crops to the tree so it reads at icon size
    view = "0 0 200 200" if is_pane else "20 22 160 172"
    # a <title> is the hover tooltip where the surface draws the SVG interactively
    tip = f"<title>{escape(title)}</title>" if title else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" '
           f'role="img">{tip}{"".join(parts)}</svg>')
    if len(svg) > SVG_LIMIT:  # never expected; drop animation rather than fail
        return render(tree, h, size="band", title=title)
    return svg


def alt_text(h: Health, source_label: str) -> str:
    look = {
        "spring": "fresh green leaves with pink blossoms",
        "summer": "a full, deep green canopy",
        "autumn": "leaves turning gold and orange, a few drifting down",
        "late_autumn": "only a few rust-coloured leaves left, falling",
        "winter": "bare branches dusted with snow",
    }[h.season]
    left = max(0.0, 100 - h.raw_percent)
    return f"Bonsai in {h.season_name.lower()}: {look}. {left:g}% {source_label} left."

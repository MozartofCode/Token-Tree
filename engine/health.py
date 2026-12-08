"""Turn a usage percentage into the bonsai's health: season, colours, foliage and copy.

Everything here is pure and deterministic, so it is easy to test and the tree
never flickers between two looks for the same number.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Tuple

# (upper bound of the band, season key, display name)
SEASONS: List[Tuple[float, str, str]] = [
    (25.0, "spring", "Spring"),
    (50.0, "summer", "Summer"),
    (75.0, "autumn", "Autumn"),
    (90.0, "late_autumn", "Late autumn"),
    (float("inf"), "winter", "Winter"),
]

# Leaf colour along the usage scale; colours between stops are blended.
LEAF_STOPS: List[Tuple[float, str]] = [
    (0.0, "#8fd16a"),    # fresh spring green
    (25.0, "#4f9d4f"),   # deep summer green
    (50.0, "#9fae3c"),   # first yellowing
    (62.0, "#e0a93b"),   # gold
    (75.0, "#e07b39"),   # orange
    (90.0, "#b5523b"),   # rust
    (100.0, "#8a6d5a"),  # last dry leaves
]

TIPS = {
    "spring": "Plenty of room to grow. Enjoy the fresh leaves.",
    "summer": "Your bonsai is in full leaf. Steady and healthy.",
    "autumn": "Leaves are turning. A good moment to keep prompts focused.",
    "late_autumn": "Most leaves have fallen. Consider pacing big tasks until the reset.",
    "winter": "Your bonsai is resting for winter. It blooms again when your limit resets.",
}

SOURCE_LABELS = {
    "five_hour": "of your 5-hour limit",
    "context": "of your context window",
}

SEASON_ORDER = ["spring", "summer", "autumn", "late_autumn", "winter"]


@dataclass(frozen=True)
class Palette:
    leaf: str
    leaf_dark: str
    trunk: str
    trunk_dark: str
    pot: str
    pot_dark: str
    blossom: str
    soil: str


@dataclass(frozen=True)
class Health:
    percent: float          # clamped 0..100, what the tree is drawn from
    raw_percent: float      # what was reported (may be > 100 or missing → 0)
    season: str
    season_name: str
    foliage: float          # 0..1, share of leaf pads still carrying leaves
    falling: int            # leaves drifting down (animation)
    blossoms: int           # spring blossoms
    snow: bool
    palette: Palette
    tip: str
    has_reading: bool = True
    extras: dict = field(default_factory=dict)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _hex_to_rgb(color: str) -> Tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def _rgb_to_hex(rgb: Tuple[float, float, float]) -> str:
    return "#" + "".join(f"{int(round(clamp(c, 0, 255))):02x}" for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    """Blend two hex colours; t=0 gives a, t=1 gives b."""
    t = clamp(t, 0.0, 1.0)
    ra, rb = _hex_to_rgb(a), _hex_to_rgb(b)
    return _rgb_to_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def shade(color: str, amount: float) -> str:
    """Darken (amount < 0) or lighten (amount > 0) a colour."""
    target = "#000000" if amount < 0 else "#ffffff"
    return mix(color, target, abs(amount))


def leaf_color(percent: float) -> str:
    p = clamp(percent)
    for (p0, c0), (p1, c1) in zip(LEAF_STOPS, LEAF_STOPS[1:]):
        if p <= p1:
            return mix(c0, c1, (p - p0) / (p1 - p0))
    return LEAF_STOPS[-1][1]


def season_for(percent: float) -> Tuple[str, str]:
    p = clamp(percent)
    for upper, key, name in SEASONS:
        if p < upper:
            return key, name
    return SEASONS[-1][1], SEASONS[-1][2]


def foliage_for(percent: float) -> float:
    """Full canopy up to 50%, then leaves thin out until almost none at 95%."""
    p = clamp(percent)
    if p <= 50:
        return 1.0
    if p >= 95:
        return 0.0
    t = (p - 50) / 45
    # ease-in so the first autumn leaves fall slowly
    return round(1.0 - t * t * (3 - 2 * t), 4)


def falling_for(percent: float) -> int:
    p = clamp(percent)
    if p < 50 or p >= 98:
        return 0
    if foliage_for(p) < 0.03:
        return 2                        # the last stragglers
    if p < 75:
        return 2 + int((p - 50) / 8)    # 2..5
    return 6 + int((p - 75) / 6)        # 6..9


def blossoms_for(percent: float) -> int:
    p = clamp(percent)
    return 0 if p >= 25 else int(round(8 * (1 - p / 25)))


def compute(percent: Optional[float]) -> Health:
    has_reading = percent is not None
    raw = float(percent) if has_reading else 0.0
    p = clamp(raw)
    season, season_name = season_for(p)
    leaf = leaf_color(p)
    palette = Palette(
        leaf=leaf,
        leaf_dark=shade(leaf, -0.28),
        trunk="#7a5236" if season != "winter" else "#6b5446",
        trunk_dark="#4e3322",
        pot="#3f6f8f",
        pot_dark="#2c4f66",
        blossom="#f6b7c8",
        soil="#5a4636",
    )
    return Health(
        percent=round(p, 1),
        raw_percent=round(raw, 1),
        season=season,
        season_name=season_name,
        foliage=foliage_for(p),
        falling=falling_for(p),
        blossoms=blossoms_for(p),
        snow=p >= 90,
        palette=palette,
        tip=TIPS[season],
        has_reading=has_reading,
    )


def parse_time(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        text = value.strip().replace("Z", "+00:00")
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def reset_text(resets_at: Optional[str], now_ms: Optional[float]) -> str:
    """'resets in 1h 12m', 'resets in 4m', 'resets any moment', or '' when unknown."""
    when = parse_time(resets_at)
    if when is None or now_ms is None:
        return ""
    now = datetime.fromtimestamp(now_ms / 1000, tz=timezone.utc)
    seconds = (when - now).total_seconds()
    if seconds <= 60:
        return "resets any moment"
    minutes = int(seconds // 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"resets in {hours}h {minutes:02d}m"
    return f"resets in {minutes}m"


def reset_short(resets_at: Optional[str], now_ms: Optional[float]) -> str:
    """The countdown alone, for compact lines: '1h 12m', '4m', '<1m', or '' when unknown."""
    long = reset_text(resets_at, now_ms)
    if not long:
        return ""
    return "<1m" if long == "resets any moment" else long[len("resets in "):]


def left(health: Health) -> float:
    """How much is left, the calmer way to say it: 63% used is 37% left."""
    return round(max(0.0, 100.0 - health.raw_percent), 1)


def label(health: Health, source: str) -> str:
    """One calm line for the band: 'Autumn · 37% of your 5-hour limit left'."""
    if not health.has_reading:
        return "Waiting for Claude's first reply…"
    return f"{health.season_name} · {left(health):g}% {SOURCE_LABELS.get(source, '')} left"

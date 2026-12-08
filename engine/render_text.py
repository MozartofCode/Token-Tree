"""The bonsai in plain text, for surfaces that cannot draw SVG (the terminal).

Rows come back as runs of (text, colour) so the shell can paint leaves, trunk
and pot separately without any ANSI escape codes.
"""
from __future__ import annotations

import random
from typing import List, Optional, Tuple

from .health import Health

Run = Tuple[str, Optional[str]]

# '@' marks a leaf position; everything else is structure.
TEMPLATE = [
    "            @@@@@         ",
    "    @@@@  @@@@@@@@        ",
    "  @@@@@@@@ \\@@@/  @@@@@   ",
    "    @@@@@\\__ |  _/@@@@@@@ ",
    "     @@@@   \\| /   @@@@   ",
    "  @@@@@@@\\__ |/           ",
    "    @@@@     |\\__@@@@@@   ",
    "             |   @@@@     ",
    "      .------|------.     ",
    "      \\_____________/     ",
    "        '         '       ",
]

POT_ROWS = {8, 9, 10}

EMOJI = {
    "spring": "🌸",
    "summer": "🌳",
    "autumn": "🍂",
    "late_autumn": "🍁",
    "winter": "❄️",
}


def _leaf_char(h: Health, rng: random.Random) -> str:
    if h.blossoms and rng.random() < h.blossoms / 40:
        return "*"
    return "&" if h.season in ("spring", "summer") else "%"


def art(h: Health, seed: int = 7) -> List[List[Run]]:
    rng = random.Random(seed)            # leaf ranks: same order at every percent
    pick = random.Random(seed + 1)       # leaf characters, kept apart from the ranks
    rows: List[List[Run]] = []
    snow = h.snow
    for r, line in enumerate(TEMPLATE):
        runs: List[Run] = []
        for ch in line:
            if ch == "@":
                rank = rng.random()
                if rank < h.foliage:
                    leaf = _leaf_char(h, pick)
                    color = h.palette.blossom if leaf == "*" else h.palette.leaf
                    runs.append((leaf, color))
                else:
                    runs.append((" ", None))
            elif ch == " ":
                runs.append((" ", None))
            elif r in POT_ROWS:
                if snow and r == 8 and ch == "-":
                    runs.append(("~", "#ffffff"))
                else:
                    runs.append((ch, h.palette.pot))
            else:
                runs.append((ch, h.palette.trunk))
        rows.append(_merge(runs))
    return rows


def _merge(runs: List[Run]) -> List[Run]:
    merged: List[Run] = []
    for text, color in runs:
        if merged and merged[-1][1] == color:
            merged[-1] = (merged[-1][0] + text, color)
        else:
            merged.append((text, color))
    # trailing spaces carry no information
    if merged and merged[-1][1] is None:
        stripped = merged[-1][0].rstrip()
        merged[-1] = (stripped, None)
        if not stripped:
            merged.pop()
    return merged


def plain(rows: List[List[Run]]) -> str:
    return "\n".join("".join(text for text, _ in row) for row in rows)


def bar(percent: float, width: int = 10) -> str:
    filled = int(round(max(0.0, min(100.0, percent)) / 100 * width))
    return "▰" * filled + "▱" * (width - filled)


def line(h: Health, label: str, reset: str) -> str:
    """The band in text: '🍂 ▰▰▰▰▱▱▱▱▱▱ Autumn · 37% of your 5-hour limit left · resets in 1h 12m'.

    The bar shows what is left, like leaves still on the tree.
    """
    parts = [EMOJI[h.season], bar(100 - h.percent), label]
    text = " ".join(parts)
    return f"{text} · {reset}" if reset else text


def compact(h: Health, source: str, short_reset: str) -> str:
    """Two numbers, no sentence: '37% ↻ 1h 12m' (↻ reads as 'resets in')."""
    amount = f"{max(0.0, 100 - h.raw_percent):g}%"
    if source != "five_hour":
        return f"{amount} of context left"
    return f"{amount} ↻ {short_reset}" if short_reset else amount


def status(h: Health, source: str, short_reset: str) -> str:
    """The whisper under the prompt: '🍂 37% ↻ 1h 12m'."""
    if not h.has_reading:
        return "🌱 …"  # no name, no sentence: the numbers arrive after the first reply
    return f"{EMOJI[h.season]} {compact(h, source, short_reset)}"


def sentence(h: Health, source: str, reset: str) -> str:
    """The full words, for a hover tooltip: '37% of your 5-hour limit left · resets in 1h 12m'."""
    if not h.has_reading:
        return "Your bonsai wakes up after Claude's first reply"
    what = "of your 5-hour limit" if source == "five_hour" else "of your context window"
    text = f"{max(0.0, 100 - h.raw_percent):g}% {what} left"
    return f"{text} · {reset}" if reset else text

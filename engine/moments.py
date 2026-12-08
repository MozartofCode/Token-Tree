"""Decide when the bonsai deserves a moment in the spotlight.

Most of the time Token Tree whispers in the status row. It speaks up, by
showing the drawn tree above the prompt, only when something changed:

- the season moved forward (summer → autumn → late autumn → winter), or
- the 5-hour window reset, when the tree blooms again.

The caller passes the previous reading; with none (the session just started)
there is no moment, so a new session never opens with a pop-up.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .health import SEASON_ORDER, Health, left

RESET_DROP = 25.0  # a fall of this many points in one step means the window reset

SEASON_TEXT = {
    "summer": "Your bonsai is in full summer leaf",
    "autumn": "Your bonsai turned autumn 🍂",
    "late_autumn": "The last leaves are falling 🍁",
    "winter": "Your bonsai is resting for winter ❄️",
}


def detect(previous: Optional[Dict[str, Any]], h: Health, source: str) -> Optional[Dict[str, str]]:
    """Return {'kind': 'season'|'reset', 'text': ...} or None."""
    if not previous or not h.has_reading:
        return None
    if previous.get("source") != source:
        return None  # switching between limit and context is not news
    try:
        before = float(previous.get("percent"))
    except (TypeError, ValueError):
        return None

    if source == "five_hour" and before - h.raw_percent >= RESET_DROP:
        return {"kind": "reset", "text": "Your limit reset. Your bonsai is blooming again 🌸"}

    old = previous.get("season")
    if old in SEASON_ORDER and SEASON_ORDER.index(h.season) > SEASON_ORDER.index(old):
        what = "of your 5-hour limit" if source == "five_hour" else "of your context window"
        return {"kind": "season", "text": f"{SEASON_TEXT[h.season]} · {left(h):g}% {what} left"}
    return None

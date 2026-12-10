"""Command-line bridge between the mod's TypeScript shell and the Python engine.

Reads one JSON request on stdin and writes one JSON view on stdout:

    request: {"percent": 63.5 | null, "source": "five_hour" | "context",
              "resetsAt": "2026-12-08T15:00:00Z" | null, "now": <ms since epoch>,
              "seed": 7, "celebrate": false, "demo": false,
              "previous": {"season", "percent", "source"} | null}
    view:    {"season", "percent", "left", "source", "label", "resetText", "tip",
              "svgBand", "svgPane", "textArt", "textLine", "statusLine",
              "bandText" ('37% ↻ 1h 12m'), "hoverText" (the full sentence),
              "color" (the season's leaf colour, for the highlighted line),
              "chipColor" / "chipColorLit" (the chip's tint, quiet and on a change),
              "moment": {"kind": "season" | "reset", "text"} | null, "alt"}

Set TOKEN_TREE_FAKE_PERCENT=0..100 to preview any season without spending tokens.
On a bad request it writes {"error": "..."} and exits with status 1.
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any, Dict, Optional

from . import health, moments, render_svg, render_text, tree

DEFAULTS: Dict[str, Any] = {
    "percent": None,
    "source": "five_hour",
    "resetsAt": None,
    "now": None,
    "seed": 7,
    "celebrate": False,
    "demo": False,
    "previous": None,
}


def _percent(value: Any) -> Optional[float]:
    fake = os.environ.get("TOKEN_TREE_FAKE_PERCENT")
    if fake not in (None, ""):
        value = fake
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"percent must be a number, got {value!r}")


def build_view(request: Dict[str, Any]) -> Dict[str, Any]:
    req = {**DEFAULTS, **{k: v for k, v in request.items() if v is not None}}
    source = req["source"] if req["source"] in health.SOURCE_LABELS else "five_hour"
    seed = int(req["seed"])
    now = float(req["now"]) if req["now"] is not None else time.time() * 1000

    h = health.compute(_percent(request.get("percent")))
    bonsai = tree.generate(seed)
    label = health.label(h, source)
    if req["demo"]:
        label += " (demo)"
    reset = health.reset_text(req["resetsAt"], now) if source == "five_hour" else ""
    short = health.reset_short(req["resetsAt"], now) if source == "five_hour" else ""
    band_text = render_text.compact(h, source, short) if h.has_reading else ""
    if req["demo"]:
        band_text += " · demo"
    hover = render_text.sentence(h, source, reset)
    rows = render_text.art(h, seed)
    moment = moments.detect(req["previous"], h, source)
    celebrate = bool(req["celebrate"]) or (moment is not None and moment["kind"] == "reset")
    return {
        "season": h.season,
        "percent": h.raw_percent,
        "source": source,
        "label": label,
        "resetText": reset,
        "tip": h.tip if h.has_reading else "Your bonsai wakes up after Claude's first reply.",
        "svgBand": render_svg.render(bonsai, h, "band", title=hover),
        "svgPane": render_svg.render(bonsai, h, "pane", celebrate=celebrate),
        "textArt": [[{"text": t, "color": c} for t, c in row] for row in rows],
        "textLine": render_text.line(h, label, reset),
        "statusLine": render_text.status(h, source, short),
        "bandText": band_text,
        "hoverText": hover,
        "color": h.palette.leaf,
        # the chip beside the model name: the season's leaf colour as a see-through
        # tint (8-digit hex), so it sits well on light and dark themes alike
        "chipColor": h.palette.leaf + "26",
        "chipColorLit": h.palette.leaf + "4d",
        "moment": moment,
        "left": health.left(h),
        "alt": render_svg.alt_text(h, health.SOURCE_LABELS[source]),
    }


def main(stdin=sys.stdin, stdout=sys.stdout) -> int:
    try:
        raw = stdin.read().strip()
        request = json.loads(raw) if raw else {}
        if not isinstance(request, dict):
            raise ValueError("request must be a JSON object")
        view = build_view(request)
    except (ValueError, TypeError, json.JSONDecodeError) as err:
        stdout.write(json.dumps({"error": str(err)}))
        return 1
    # ASCII-only JSON (emoji as \uXXXX escapes): safe on any console encoding,
    # Windows' cp1252 included, and the shell's JSON.parse reads it unchanged.
    stdout.write(json.dumps(view, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())

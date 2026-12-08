"""Render the README's season images into assets/ (SVG, animations included).

    python3 scripts/make_assets.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import health, render_svg, tree  # noqa: E402

SHOTS = {"spring": 8, "summer": 38, "autumn": 64, "late_autumn": 84, "winter": 96}


def main() -> None:
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    bonsai = tree.generate(7)
    for name, pct in SHOTS.items():
        svg = render_svg.render(bonsai, health.compute(pct), "pane")
        (out / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(out / f"{name}.svg")
    icon = render_svg.render(bonsai, health.compute(10), "pane")
    (out / "icon.svg").write_text(icon, encoding="utf-8")


if __name__ == "__main__":
    main()

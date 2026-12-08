"""Write preview.html with the bonsai at every season, to eyeball the art.

    python3 scripts/preview.py && open preview.html
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import health, render_svg, tree  # noqa: E402

PERCENTS = [0, 15, 35, 55, 68, 82, 93, 100]


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    bonsai = tree.generate(seed)
    cards = []
    for pct in PERCENTS:
        h = health.compute(pct)
        pane = render_svg.render(bonsai, h, "pane")
        band = render_svg.render(bonsai, h, "band")
        cards.append(
            f'<figure><div class="pane">{pane}</div>'
            f'<figcaption><span class="band">{band}</span>{health.label(h, "five_hour")}'
            f'<br><small>{len(pane):,} chars</small></figcaption></figure>')
    html = f"""<!doctype html><meta charset="utf-8"><title>Token Tree preview</title>
<style>
body{{font:14px -apple-system,system-ui,sans-serif;background:#f4f2ee;margin:24px;color:#333}}
body.dark{{background:#1e1e1e;color:#ddd}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:18px}}
figure{{margin:0}} .pane svg{{width:100%;height:auto}}
.band svg{{width:28px;height:28px;vertical-align:middle;margin-right:6px}}
</style>
<p><button onclick="document.body.classList.toggle('dark')">Toggle dark</button> seed {seed}</p>
<main>{''.join(cards)}</main>"""
    out = ROOT / "preview.html"
    out.write_text(html, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()

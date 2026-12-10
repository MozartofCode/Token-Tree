"""Render the README's images into assets/, straight from the engine (SVG, animated).

    python3 scripts/make_assets.py

- assets/<season>.svg   one card per season
- assets/timelapse.svg  the tree through a whole 5-hour window, looping like a GIF
- assets/in-app-*.svg   illustrations of the band and pane in the desktop app and terminal
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import bonsai as bridge  # noqa: E402
from engine import health, render_svg, tree  # noqa: E402

SEED = 7
SHOTS = {"spring": 8, "summer": 38, "autumn": 64, "late_autumn": 84, "winter": 96}
TIMELAPSE = [4, 16, 30, 42, 55, 66, 76, 86, 94, 100, 2]
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
NOW_MS = 1_796_727_600_000  # a fixed clock so the images never change between runs


def nest(svg: str, x: float, y: float, w: float, h: float) -> str:
    """Place a rendered tree inside a larger drawing."""
    return svg.replace("<svg ", f'<svg x="{x}" y="{y}" width="{w}" height="{h}" ', 1)


def view(pct: float, previous: dict = None) -> dict:
    return bridge.build_view({
        "percent": pct, "source": "five_hour", "seed": SEED, "now": NOW_MS,
        "resetsAt": "2026-12-08T13:12:00Z" if pct < 100 else "2026-12-08T10:20:00Z",
        "previous": previous,
    })


def progress(x: float, y: float, w: float, pct: float, color: str, label: str) -> str:
    fill = w * min(pct, 100) / 100
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="12" fill="#6b6b6b">{escape(label)}</text>'
            f'<text x="{x + w}" y="{y}" font-family="{FONT}" font-size="12" fill="#6b6b6b" '
            f'text-anchor="end">{pct:g}%</text>'
            f'<rect x="{x}" y="{y + 8}" width="{w}" height="6" rx="3" fill="#e6e3dc"/>'
            f'<rect x="{x}" y="{y + 8}" width="{fill:.1f}" height="6" rx="3" fill="{color}"/>')


def timelapse() -> str:
    bonsai = tree.generate(SEED)
    n = len(TIMELAPSE)
    dur = n * 1.6
    frames = []
    for i, pct in enumerate(TIMELAPSE):
        h = health.compute(pct)
        card = nest(render_svg.render(bonsai, h, "pane"), 0, 0, 320, 320)
        caption = "Reset · it blooms again" if i == n - 1 else health.label(h, "five_hour")
        if i == 0:
            values, times = "1;0", f"0;{1 / n:.4f}"
        elif i == n - 1:
            values, times = "0;1", f"0;{i / n:.4f}"
        else:
            values, times = "0;1;0", f"0;{i / n:.4f};{(i + 1) / n:.4f}"
        frames.append(
            f'<g opacity="{1 if i == 0 else 0}">'
            f'<animate attributeName="opacity" values="{values}" keyTimes="{times}" '
            f'calcMode="discrete" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            f'{card}'
            f'<text x="160" y="346" font-family="{FONT}" font-size="15" font-weight="600" '
            f'fill="#3b3b3b" text-anchor="middle">{escape(caption)}</text>'
            f'{progress(40, 362, 240, round(100 - pct, 1), h.palette.leaf if pct < 95 else "#8a6d5a", "5-hour limit left")}'
            f'</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 392" width="320" height="392" '
            f'role="img"><title>Token Tree through a 5-hour window</title>'
            f'<rect width="320" height="392" rx="16" fill="#fbfaf7"/>{"".join(frames)}</svg>')


def chat_lines(x: float, y: float, widths, color="#e9e6df") -> str:
    out = []
    for i, w in enumerate(widths):
        out.append(f'<rect x="{x}" y="{y + i * 18}" width="{w}" height="9" rx="4.5" fill="{color}"/>')
    return "".join(out)


def whisper(x: float, y: float, v: dict, fill: str = "#8a8a8a", font: str = FONT,
            lit: bool = False) -> str:
    """The line under the prompt: dim every day, lit in the season's colour on a change."""
    if lit:
        glyph, _, rest = v["statusLine"].partition(" ")
        return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="12">'
                f'<tspan fill="{fill}">{escape(glyph)} </tspan>'
                f'<tspan fill="{v["color"]}" font-weight="600">{escape(rest)}</tspan></text>')
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="12" fill="{fill}">'
            f'{escape(v["statusLine"])}</text>')


def chip(right: float, y: float, v: dict, lit: bool = False) -> str:
    """The chip beside the model name, its right edge at `right`: emoji and numbers
    on a see-through tint of the season's colour, brighter on a change."""
    glyph, _, rest = v["statusLine"].partition(" ")
    width = 16 + 7.6 * len(rest) + 26
    x = right - width
    alpha = ".30" if lit else ".15"
    weight = "600" if lit else "500"
    return (f'<rect x="{x}" y="{y - 14}" width="{width}" height="20" rx="10" '
            f'fill="{v["color"]}" fill-opacity="{alpha}"/>'
            f'<text x="{x + 9}" y="{y}" font-family="{FONT}" font-size="12">'
            f'<tspan>{escape(glyph)} </tspan>'
            f'<tspan fill="{v["color"]}" font-weight="{weight}">{escape(rest)}</tspan></text>')


def model_labels(right: float, y: float) -> str:
    """The app's own labels at the right of the row under the prompt."""
    return (f'<text x="{right}" y="{y}" font-family="{FONT}" font-size="12" fill="#8a8a8a" '
            f'text-anchor="end"><tspan fill="#2f2f2f">Opus 5.5</tspan>'
            f'<tspan dx="10">Medium</tspan><tspan dx="10">Auto</tspan></text>')


def composer(x: float, y: float, w: float) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="64" rx="14" fill="#ffffff" stroke="#dcd8cf"/>'
            f'<text x="{x + 18}" y="{y + 27}" font-family="{FONT}" font-size="13.5" fill="#a3a09a">'
            f'Reply…</text>'
            f'<circle cx="{x + w - 26}" cy="{y + 40}" r="13" fill="#d97757" opacity=".9"/>'
            f'<path d="M{x + w - 26},{y + 46} v-12 m-5,5 l5,-5 l5,5" stroke="#fff" stroke-width="2" '
            f'fill="none" stroke-linecap="round"/>')


def window(w: float, h: float, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img"><title>{escape(title)}</title>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="#f8f7f3" stroke="#dedad1"/>'
            f'<circle cx="22" cy="20" r="5.5" fill="#ff5f57"/><circle cx="40" cy="20" r="5.5" fill="#febc2e"/>'
            f'<circle cx="58" cy="20" r="5.5" fill="#28c840"/>'
            f'<line x1="0" y1="40" x2="{w}" y2="40" stroke="#e6e2d9"/>'
            f'{body}'
            f'<text x="{w - 14}" y="{h - 10}" font-family="{FONT}" font-size="10" fill="#b2aea6" '
            f'text-anchor="end">Illustration · drawn by the Token Tree engine</text></svg>')


def in_app_band() -> str:
    v = view(52, previous={"season": "summer", "percent": 48, "source": "five_hour"})
    body = (chat_lines(410, 70, [260, 180], "#ece7dc")
            + chat_lines(60, 120, [520, 480, 540, 300])
            + chat_lines(60, 210, [500, 360])
            + composer(52, 300, 656)
            + chip(540, 386, v, lit=True)
            + model_labels(700, 386))
    return window(760, 410, body, "The chip beside the model lights up: the bonsai turned autumn")


def in_app_pane() -> str:
    v = view(64)
    h = health.compute(64)
    pane_x = 590
    tree_svg = nest(v["svgPane"], pane_x + 30, 96, 240, 240)
    pane = (f'<rect x="{pane_x}" y="40" width="310" height="480" fill="#fdfcfa"/>'
            f'<line x1="{pane_x}" y1="40" x2="{pane_x}" y2="520" stroke="#e6e2d9"/>'
            f'<text x="{pane_x + 20}" y="66" font-family="{FONT}" font-size="13" font-weight="600" '
            f'fill="#4a4a4a">Bonsai</text>'
            f'<text x="{pane_x + 288}" y="66" font-family="{FONT}" font-size="15" fill="#9a968e" '
            f'text-anchor="middle">×</text>'
            f'<text x="{pane_x + 20}" y="90" font-family="{FONT}" font-size="14" font-weight="600" '
            f'fill="#2f2f2f">{escape(v["label"])}</text>'
            f'{tree_svg}'
            f'{progress(pane_x + 20, 360, 270, v["left"], h.palette.leaf, "5-hour limit left")}'
            f'<text x="{pane_x + 20}" y="402" font-family="{FONT}" font-size="12.5" fill="#8a8a8a">'
            f'Your limit {escape(v["resetText"])}.</text>'
            f'<text font-family="{FONT}" font-size="12.5" fill="#3b3b3b">'
            f'<tspan x="{pane_x + 20}" y="428">Leaves are turning. A good moment to keep</tspan>'
            f'<tspan x="{pane_x + 20}" y="446">prompts focused.</tspan></text>')
    body = (chat_lines(300, 70, [250, 170], "#ece7dc")
            + chat_lines(40, 120, [480, 440, 500, 280])
            + chat_lines(40, 210, [470, 380, 430])
            + chat_lines(40, 290, [330])
            + composer(32, 410, 530)
            + chip(398, 496, v)
            + model_labels(556, 496)
            + pane)
    return window(900, 520, body, "Token Tree's side pane, opened with /bonsai")


def in_app_terminal() -> str:
    v = view(64)
    lines = []
    y = 70
    lines.append(f'<text x="24" y="{y}" fill="#9aa4ae">&gt; tidy up the settings page and add tests</text>')
    y += 22
    lines.append(f'<text x="24" y="{y}" fill="#d7dde3">⏺ Done: 4 files changed, 12 tests passing.</text>')
    y += 30
    lines.append(f'<text x="24" y="{y}" fill="#d7dde3">&gt; /bonsai</text>')
    y += 24
    lines.append(f'<text x="24" y="{y}" fill="#ffffff" font-weight="700">{escape(v["label"])}</text>')
    for row in v["textArt"]:
        y += 17
        spans = "".join(
            f'<tspan fill="{run["color"] or "#d7dde3"}">{escape(run["text"])}</tspan>' for run in row)
        lines.append(f'<text x="24" y="{y}" xml:space="preserve">{spans}</text>')
    y += 28
    lines.append(f'<rect x="16" y="{y}" width="728" height="34" rx="6" fill="none" stroke="#4b5560"/>'
                 f'<text x="28" y="{y + 22}" fill="#d7dde3">&gt; <tspan fill="#5d6772">▌</tspan></text>')
    y += 54
    lines.append(whisper(24, y, v, fill="#8b949e", font=MONO))
    height = y + 30
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" width="760" '
            f'height="{height}" role="img"><title>Token Tree in the terminal</title>'
            f'<rect width="760" height="{height}" rx="12" fill="#161b22"/>'
            f'<circle cx="22" cy="20" r="5.5" fill="#ff5f57"/><circle cx="40" cy="20" r="5.5" fill="#febc2e"/>'
            f'<circle cx="58" cy="20" r="5.5" fill="#28c840"/>'
            f'<g font-family="{MONO}" font-size="13.5">{"".join(lines)}</g>'
            f'<text x="746" y="{height - 10}" font-family="{FONT}" font-size="10" fill="#5d6772" '
            f'text-anchor="end">Illustration · drawn by the Token Tree engine</text></svg>')


def main() -> None:
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    bonsai = tree.generate(SEED)
    files = {f"{name}.svg": render_svg.render(bonsai, health.compute(pct), "pane")
             for name, pct in SHOTS.items()}
    files["icon.svg"] = render_svg.render(bonsai, health.compute(10), "pane")
    files["timelapse.svg"] = timelapse()
    files["in-app-band.svg"] = in_app_band()
    files["in-app-pane.svg"] = in_app_pane()
    files["in-app-terminal.svg"] = in_app_terminal()
    for name, svg in files.items():
        (out / name).write_text(svg, encoding="utf-8")
        print(out / name, f"{len(svg):,} chars")


if __name__ == "__main__":
    main()

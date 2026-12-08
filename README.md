# Token Tree 🌳

**A calm little bonsai that shows how much of your Claude plan limit you have used.**

Token Tree replaces staring at a number with something you can read at a glance. As you use
your **5-hour plan limit**, your bonsai moves through the seasons, and when the window resets
it blooms again with a shower of petals.

| Spring · 0–25% | Summer · 25–50% | Autumn · 50–75% | Late autumn · 75–90% | Winter · 90–100% |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/spring.svg" width="150" alt="Bonsai in spring with pink blossoms"> | <img src="assets/summer.svg" width="150" alt="Bonsai in summer, full green canopy"> | <img src="assets/autumn.svg" width="150" alt="Bonsai in autumn, golden leaves"> | <img src="assets/late_autumn.svg" width="150" alt="Bonsai in late autumn, few rust leaves"> | <img src="assets/winter.svg" width="150" alt="Bonsai in winter, bare branches with snow"> |

## Install

At the prompt of a Claude Code session:

```
/plugin install token-tree --marketplace MozartofCode/Token-Tree
```

Answer `y` to add the marketplace, then pick a scope. Token Tree needs **python3** on your
machine (macOS and most developer setups already have it). There is nothing to `pip install`.

## Using it

- **Above the prompt**: a small bonsai with one calm line, e.g.
  `Autumn · 63% of 5-hour limit · resets in 1h 12m`. Press **Open** for the big view.
- **`/bonsai`** opens a side pane with a larger animated tree (falling leaves, snow),
  a progress bar, when your limit resets, and a gentle tip for the season.
- **`/bonsai hide`** / **`/bonsai show`** hides or brings back the band above the prompt
  (remembered across sessions).
- Every person gets their **own tree shape**, kept from session to session.
- In the terminal the tree is drawn in coloured text; in the desktop app it is a vector image.
- If your account reports no plan limit (for example an API key), the tree follows your
  **context window** instead, and says so.

## How it works

```
Claude Code ──usage──▶ hooks/register.tsx ──JSON──▶ engine/bonsai.py (Python)
                         (thin shell)      ◀─SVG + text─  health · tree · render
```

- `hooks/register.tsx` is a small shell: Claude Code mods must start from a TypeScript hooks
  module. It reads `$.session.usage()`, sends the numbers to Python, caches the answer, and
  draws it. It refreshes after each reply, when the session goes idle, and once a minute.
- `engine/` holds all the logic, in standard-library Python:
  - `health.py`: usage % → season, colours, leaf density, copy, reset countdown
  - `tree.py`: a seeded informal-upright (moyogi) bonsai skeleton
  - `render_svg.py`: the pane card and the band icon, with SMIL animation
  - `render_text.py`: the coloured text tree for the terminal
  - `bonsai.py`: the stdin → stdout JSON bridge

**Privacy:** Token Tree makes no network requests. It only reads the usage figures Claude
Code already shows you.

## Development

```bash
python3 -m unittest discover -s tests -t .   # engine tests
claude plugin test .                         # shell tests
claude plugin validate .
python3 scripts/preview.py && open preview.html   # every season side by side
TOKEN_TREE_FAKE_PERCENT=80 claude                 # preview a season live
python3 scripts/dev_sync.py ~/.claude/dev-mods/<session-id>   # hot-reload into a session
python3 scripts/make_assets.py                    # regenerate the README images
```

## License

MIT

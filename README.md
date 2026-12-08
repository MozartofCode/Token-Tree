<div align="center">

# Token Tree 🌳

**A calm little bonsai that shows how much of your Claude plan limit you've used.**

[![License: MIT](https://img.shields.io/badge/License-MIT-3f8f4a.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3f6f8f.svg)](#requirements)
[![No dependencies](https://img.shields.io/badge/dependencies-none-e0a93b.svg)](#how-it-works)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg)](#install)

<img src="assets/timelapse.svg" width="300" alt="Animated timelapse: the bonsai moves from spring blossoms through summer and autumn to a snowy winter, then blooms again">

</div>

Watching a usage number go up is stressful. Token Tree turns it into something you can read at a
glance without thinking about it. As you use your **5-hour plan limit**, your bonsai moves
through the seasons. When the window resets, it blooms again in a shower of petals.

## What it looks like

**Above the prompt:** one calm line that is always there.

<img src="assets/in-app-band.svg" width="760" alt="Illustration of the desktop app with a small autumn bonsai and the line 'Autumn · 64% of 5-hour limit · resets in 2h 12m' above the message box">

**`/bonsai`:** a side pane with a larger, animated tree, a progress bar, the reset time and a gentle tip.

<img src="assets/in-app-pane.svg" width="760" alt="Illustration of the side pane with a large autumn bonsai, a progress bar at 64%, the reset time and a tip">

**In the terminal:** the same tree, drawn in coloured text.

<img src="assets/in-app-terminal.svg" width="760" alt="Illustration of the terminal with a text-drawn bonsai and a one-line usage band above the prompt">

<sub>These pictures are illustrations made by the plugin's own drawing engine. The tree, text and
colours are exactly what the plugin draws; the window around them is simplified.</sub>

### The seasons

| Spring · 0–25% | Summer · 25–50% | Autumn · 50–75% | Late autumn · 75–90% | Winter · 90–100% |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/spring.svg" width="140" alt="Bonsai in spring with pink blossoms"> | <img src="assets/summer.svg" width="140" alt="Bonsai in summer with a full green canopy"> | <img src="assets/autumn.svg" width="140" alt="Bonsai in autumn with golden leaves"> | <img src="assets/late_autumn.svg" width="140" alt="Bonsai in late autumn with a few rust-coloured leaves"> | <img src="assets/winter.svg" width="140" alt="Bonsai in winter with bare, snowy branches"> |
| Fresh leaves and blossoms | A full, steady canopy | Leaves turn gold and start to fall | Only a few leaves left | Bare branches and snow |

Every person gets their **own tree shape**, which stays the same from session to session.

## Install

At the prompt of any Claude Code session:

```
/plugin install token-tree --marketplace MozartofCode/Token-Tree
```

Answer `y` to add the marketplace, then pick a scope. The bonsai appears above your prompt
right away.

Prefer the command line? This does the same thing:

```bash
claude plugin marketplace add MozartofCode/Token-Tree
claude plugin install token-tree@token-tree
```

### Requirements

- **Claude Code** with plugin hooks support (built and tested on 2.1.335), in the terminal,
  the desktop app or an editor.
- **python3** (3.9 or newer) on your `PATH`. macOS and most developer machines already have it.
  On Windows, `python` works too. Nothing to `pip install`: the engine uses only Python's
  standard library.

## Try it in 30 seconds

```
/bonsai demo
```

The demo plays a whole 5-hour window in about 30 seconds, from spring blossoms to winter snow,
ends with the reset bloom, and then goes back to your real usage. It spends no tokens.

## Commands

| Command | What it does |
| --- | --- |
| `/bonsai` | Opens the side pane with the large animated tree |
| `/bonsai demo` | Plays every season in about 30 seconds, without using tokens |
| `/bonsai hide` | Hides the line above the prompt (remembered across sessions) |
| `/bonsai show` | Brings it back |

You can also press **Open** on the line above the prompt to open the pane.

## What the tree measures

- **Your 5-hour plan limit**, as Claude Code reports it after each reply: how much of the window
  you've used and when it resets.
- **Your context window, as a fallback.** Some accounts (for example API-key accounts) report no
  plan limit. The tree then follows how full the current conversation is, and the line says
  "of context window" so it's always clear which one you're looking at.

The tree refreshes after every reply, when the session goes idle, and once a minute so the
reset countdown stays current.

## Testing it yourself (for development)

You need a clone of the repository:

```bash
git clone https://github.com/MozartofCode/Token-Tree.git
cd Token-Tree
```

**1. Run the tests**

```bash
python3 -m unittest discover -s tests -t .   # the Python engine (42 tests)
claude plugin test .                         # the Claude Code shell (5 tests)
claude plugin validate .                     # manifest, hooks and type checks
```

**2. Load your working copy into Claude Code** (no install needed):

```bash
claude --plugin-dir .
```

Then type `/bonsai demo` in that session. Edits to the files reload by themselves.
In the desktop app, add the folder to `CLAUDE_CODE_PLUGIN_DIRS` in the `env` block of
`~/.claude/settings.json` instead:

```json
{ "env": { "CLAUDE_CODE_PLUGIN_DIRS": "/full/path/to/Token-Tree" } }
```

**3. Preview any season on demand**

```bash
TOKEN_TREE_FAKE_PERCENT=80 claude --plugin-dir .   # pin the tree at 80%
python3 scripts/preview.py && open preview.html    # every season side by side in a browser
```

**4. Test the real install flow** from your local folder, exactly as users will:

```bash
claude plugin marketplace add ./
claude plugin install token-tree@token-tree
```

## How it works

```
Claude Code ──usage──▶ hooks/register.tsx ──JSON──▶ engine/bonsai.py  (Python)
                         (thin shell)      ◀─SVG + text── health · tree · render
```

- **`hooks/register.tsx`** is a small shell, because Claude Code plugins start from a TypeScript
  hooks module. It reads the usage figures, sends them to Python, caches the answer and draws it.
- **`engine/`** holds all of the logic, in standard-library Python:

| File | Job |
| --- | --- |
| `health.py` | Usage % → season, colours, leaf density, wording and reset countdown |
| `tree.py` | A seeded, informal-upright (*moyogi*) bonsai skeleton |
| `render_svg.py` | The pane card and the small icon, with SMIL animation (falling leaves, snow, petals) |
| `render_text.py` | The coloured text tree for the terminal |
| `bonsai.py` | The stdin → stdout JSON bridge the shell calls |

Python is started with `python3 -I`, which isolates it from your environment variables and
user site-packages, and it is given only the numbers it needs.

## Privacy and security

- **No network access.** Token Tree makes no requests of any kind; its manifest declares no hosts.
- **No data collected.** Nothing leaves your machine. It reads only the usage figures Claude Code
  already shows you.
- **What it stores:** your tree's shape number and whether you hid the line, in Claude Code's own
  plugin store on your computer.
- **What it runs:** only its own `engine/` with your local `python3`, with a 15-second timeout.

Found a security problem? See [SECURITY.md](SECURITY.md).

## Troubleshooting

| You see | What to do |
| --- | --- |
| "Token Tree needs python3 to grow" | Install Python 3.9+ and make sure `python3 --version` works in a terminal, then start a new session. |
| "Token Tree is sprouting…" | Normal at the start: the tree appears after Claude's first reply. |
| "of context window" instead of "of 5-hour limit" | Your account reports no plan limit, so the tree follows the context window. |
| Nothing above the prompt | You may have hidden it: run `/bonsai show`. |
| `/bonsai` is not recognised | Check that the plugin is installed and enabled: `claude plugin list`. |

## Uninstall

```bash
claude plugin uninstall token-tree@token-tree
```

## Disclaimer

- Token Tree is an independent, open-source project. It is **not made, endorsed or supported by
  Anthropic**. "Claude" and "Claude Code" are trademarks of Anthropic, PBC, used here only to
  say what this plugin works with.
- The tree shows the usage figures Claude Code reports. They can lag behind or differ from what
  Anthropic counts. **The tree is a friendly indicator, not a billing or quota tool.** Check
  your account settings for the authoritative numbers, and don't make financial decisions
  from it.
- Claude Code's plugin interface is in early access and may change. A future Claude Code
  release could change how Token Tree behaves until the plugin is updated.
- The software is provided "as is", without warranty of any kind. See [LICENSE](LICENSE).

## Contributing

Ideas, bug reports and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to
set up, test and preview your changes, and [CHANGELOG.md](CHANGELOG.md) for what changed in each
release.

## License

[MIT](LICENSE) © 2026 Bertan Berker

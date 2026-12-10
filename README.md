<div align="center">

# Token Tree 🌳

**A calm little bonsai that shows how much of your Claude plan limit you have left.**

[![License: MIT](https://img.shields.io/badge/License-MIT-3f8f4a.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3f6f8f.svg)](#requirements)
[![No dependencies](https://img.shields.io/badge/dependencies-none-e0a93b.svg)](#how-it-works)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg)](#install)

<img src="assets/timelapse.svg" width="300" alt="Animated timelapse: the bonsai moves from spring blossoms through summer and autumn to a snowy winter, then blooms again">

</div>

Watching a usage number go up is stressful. Token Tree turns it into something you can read at a
glance without thinking about it. As you use your **5-hour plan limit**, your bonsai moves
through the seasons. When the window resets, it blooms again in a shower of petals.

It stays quiet: a small chip beside the model name tells you what's **left**, and it only lights
up when something actually changes.

## What it looks like

**Every day: a chip.** A small badge in the season's colour beside the model name under the
message box, for example `🍂 48% ↻ 2h 12m`: how much of your limit is left, and ↻ when it resets.
Nothing sits above the message box.

**When something changes: it lights up.** When your bonsai moves into a new season, or your
limit resets, the chip turns brighter. It goes quiet again after your next message or after five
minutes.

<img src="assets/in-app-band.svg" width="760" alt="Illustration of the desktop app: under the message box, an orange chip reading '48% ↻ 2h 12m' beside Opus 5.5, Medium and Auto">

**`/bonsai`:** a side pane with a larger, animated tree, a progress bar, the reset time and a gentle tip.

<img src="assets/in-app-pane.svg" width="760" alt="Illustration of the side pane with a large autumn bonsai, a progress bar showing 36% left, the reset time and a tip">

**In the terminal:** the same tree, drawn in coloured text.

<img src="assets/in-app-terminal.svg" width="760" alt="Illustration of the terminal with a text-drawn bonsai and the one-line usage summary under the prompt">

<sub>These pictures are illustrations made by the plugin's own drawing engine. The tree, text and
colours are exactly what the plugin draws; the window around them is simplified.</sub>

### The seasons

| Spring · 100–75% left | Summer · 75–50% left | Autumn · 50–25% left | Late autumn · 25–10% left | Winter · under 10% left |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/spring.svg" width="140" alt="Bonsai in spring with pink blossoms"> | <img src="assets/summer.svg" width="140" alt="Bonsai in summer with a full green canopy"> | <img src="assets/autumn.svg" width="140" alt="Bonsai in autumn with golden leaves"> | <img src="assets/late_autumn.svg" width="140" alt="Bonsai in late autumn with a few rust-coloured leaves"> | <img src="assets/winter.svg" width="140" alt="Bonsai in winter with bare, snowy branches"> |
| Fresh leaves and blossoms | A full, steady canopy | Leaves turn gold and start to fall | Only a few leaves left | Bare branches and snow |

Every person gets their **own tree shape**, which stays the same from session to session.

## Install

At the prompt of any Claude Code session:

```
/plugin install token-tree --marketplace MozartofCode/Token-Tree
```

Answer `y` to add the marketplace, then pick a scope. Your bonsai's chip appears beside the model
name under the message box after Claude's next reply.

Prefer the command line? This does the same thing:

```bash
claude plugin marketplace add MozartofCode/Token-Tree
claude plugin install token-tree@token-tree
```

### Requirements

- **Claude Code** with plugin hooks support (built and tested on 2.1.335): the **Code** tab of
  the Claude desktop app, Claude Code in a terminal, or Claude Code in VS Code or JetBrains.
  Token Tree is a Claude Code plugin, so it does not appear in regular chats in the Claude app
  or on claude.ai.
- **python3** (3.9 or newer) on your `PATH`. macOS and most developer machines already have it.
  On Windows, `python` works too. Nothing to `pip install`: the engine uses only Python's
  standard library.

## Try it in 30 seconds

```
/bonsai demo
```

The demo plays a whole 5-hour window in about 30 seconds, from spring blossoms to winter snow,
ends with the reset bloom, and then goes back to your real usage. It spends no tokens.
Watch the chip under the message box and the side pane while it plays.

## Commands

| Command | What it does |
| --- | --- |
| `/bonsai` | Opens the side pane with the large animated tree |
| `/bonsai demo` | Plays every season in about 30 seconds, without using tokens |
| `/bonsai icon` | Just the season's tree beside the model name for this session, no numbers; it lights up on a change |
| `/bonsai hide` | Hides the chip; `/bonsai` still opens the tree |
| `/bonsai show` | Brings the full chip back |

Hiding is remembered across sessions. Icon mode lasts for the current session, so every new
session starts with the numbers.

## What the tree measures

- **Your 5-hour plan limit**, as Claude Code reports it after each reply: how much of the window
  you've used and when it resets.
- **Your context window, as a fallback.** Some accounts (for example API-key accounts) report no
  plan limit. The tree then follows how full the current conversation is, and the chip says
  "of context left" so it's always clear which one you're looking at.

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
python3 -m unittest discover -s tests -t .   # the Python engine (58 tests)
claude plugin test .                         # the Claude Code shell (17 tests)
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
| `moments.py` | Decides when a change deserves a highlight (a new season, a reset) |
| `tree.py` | A seeded, informal-upright (*moyogi*) bonsai skeleton |
| `render_svg.py` | The pane card and the small icon, with SMIL animation (falling leaves, snow, petals) |
| `render_text.py` | The coloured text tree for the terminal |
| `bonsai.py` | The stdin → stdout JSON bridge the shell calls |

Python is started with `python3 -I`, which isolates it from your environment variables and
user site-packages, and it is given only the numbers it needs.

## Privacy and security

- **No network access.** Token Tree makes no network requests of any kind.
- **No data collected.** Nothing leaves your machine. It reads only the usage figures Claude Code
  already shows you.
- **What it stores:** your tree's shape number, whether you hid it, and your last 5-hour reading
  (the percentage and reset time) so a new session can show it straight away, in Claude Code's own
  plugin store on your computer.

### What it runs

Token Tree runs one program: **your local Python 3**, to draw the tree. It tries `python3`, then
`python`, always with this fixed command and nothing else:

```text
python3 -I -c "import os,runpy,sys;sys.path.insert(0,os.environ['CLAUDE_PLUGIN_ROOT']);runpy.run_module('engine.bonsai',run_name='__main__')"
```

- **Why Python:** all of the tree's logic (seasons, colours, the drawing) lives in the plugin's own
  `engine/` folder, written in standard-library Python. Nothing is downloaded or installed.
- **`-I`** runs Python in isolated mode: it ignores your Python environment variables and user
  site-packages.
- **`CLAUDE_PLUGIN_ROOT`** is the plugin's own install folder, which Claude Code provides through
  its hook environment. Token Tree reads no other environment value, and no keys or secrets.
- Each run has a 15-second timeout and exits when it has answered.

### What it sends, and where

Each time the tree refreshes, the hooks module sends one small JSON message to that local Python
process on its standard input, and to nowhere else:

```json
{"percent": 63, "source": "five_hour", "resetsAt": "2026-12-09T23:12:00Z", "now": 1796900000000, "seed": 3107, "celebrate": false, "previous": {"season": "autumn", "percent": 63, "source": "five_hour"}}
```

That is: how much of your 5-hour limit (or context window) is used, when it resets, the current
time, your tree's shape number and the last reading. Python answers with the drawing (SVG and
text) on its standard output. The message never leaves your computer.

### What its hooks do

| Hook | What it does |
| --- | --- |
| `session.start` | Registers the `/bonsai` command, loads your settings and draws the first tree |
| `command.run` (`/bonsai`) | Opens the pane, plays the demo, or switches chip, icon and hidden |
| `prompt.submit` | Ends a highlight when you send your next message; the message itself is untouched |
| `turn.complete`, `session.state` | Refresh the tree after each reply and when the session goes idle |
| `ui.render` (`SessionMode`) | Draws the chip beside the model name |
| `ui.render` (`Pane`) | Draws the large tree in the side pane |

Found a security problem? See [SECURITY.md](SECURITY.md).

## Troubleshooting

| You see | What to do |
| --- | --- |
| "🌱 needs python3" | Install Python 3.9+ and make sure `python3 --version` works in a terminal, then start a new session. |
| Just "🌱" | Normal the very first time: the numbers appear after Claude's first reply. After that, new sessions start with your last reading. |
| "of context left" instead of a reset time | Your account reports no plan limit, so the tree follows the context window. |
| Only a tree, no numbers | You're in icon mode for this session: run `/bonsai show` for the full chip, or `/bonsai` for the details. |
| Nothing beside the model name | You may have hidden it: run `/bonsai show`. |
| The chip sits next to the model name, not at the far left | That's expected: Claude Code places plugin items beside its own labels in that row. |
| `/bonsai` is not recognised | Check that you're in Claude Code (not a regular Claude chat), and that the plugin is installed and enabled: `claude plugin list`. |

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

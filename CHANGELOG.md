# Changelog

All notable changes to Token Tree are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [1.3.3] - 2026-12-09

### Changed
- The README says exactly what Token Tree runs (one fixed Python command, and why), what it sends
  (one small JSON message to that local process, and nowhere else) and what each hook does.
- Removed the `network` field from `plugin.json`, which Claude Code does not read.

## [1.3.2] - 2026-12-09

### Fixed
- A new session showed "🌱 …" until Claude's first reply. It now shows your last 5-hour reading
  straight away (or a fresh window if that one has reset), and the first-ever start shows a plain
  🌱 with no tint.

## [1.3.1] - 2026-12-09

### Changed
- `/bonsai icon` lasts for the current session only, so every new session starts with the
  numbers. Hiding is still remembered.
- The README says plainly that Token Tree runs in Claude Code, not in regular Claude chats.

## [1.3.0] - 2026-12-09

### Added
- `/bonsai icon`: just the season's tree beside the model name, with no numbers. It lights up on
  a change; `/bonsai show` brings the full chip back.

### Changed
- The line is now a chip in the season's colour beside the model name, under the message box,
  so it looks the same in every window size.
- Nothing appears above the message box any more. When the season changes or your limit resets,
  the chip lights up until your next message or five minutes.

## [1.2.2] - 2026-12-09

### Changed
- The tree on the line under the prompt is drawn a size larger than the numbers.

## [1.2.1] - 2026-12-08

### Fixed
- The line under the prompt no longer has "token-tree" in front of it and sits at the left:
  Token Tree now draws it in the hint row itself instead of the app's footer.
- Before Claude's first reply the line is just `🌱 …`.

## [1.2.0] - 2026-12-08

Fewer words.

### Changed
- The line under the prompt is now two numbers: `🍂 37% ↻ 1h 12m` (left, and when it resets).
- A moment above the prompt shows just the small tree and the same two numbers, instead of a
  sentence. Hover the tree for the full sentence.

### Removed
- `/bonsai style`. `/bonsai hide` and `/bonsai show` remain; the 1.1 `band` and `whisper` styles
  fold back into the default.

## [1.1.1] - 2026-12-08

### Fixed
- Windows: the engine crashed writing emoji to a cp1252 console, so the tree never appeared and
  Token Tree said it needed python3. The engine now sends ASCII-only JSON.

## [1.1.0] - 2026-12-08

A calmer default: Token Tree now whispers, and only shows the tree when something changes.

### Added
- **Auto style (the new default).** A small line under the prompt, for example
  `🍂 48% left · resets in 2h 12m`. The drawn tree appears above the prompt only for a moment:
  when your bonsai moves into a new season or your limit resets. It steps back after your next
  message, after five minutes, or with ×.
- `/bonsai style auto|whisper|band|off` to choose how Token Tree shows itself, remembered across
  sessions. `band` keeps the 1.0 look.

### Changed
- Wording shows what is **left** instead of what is used ("37% of your 5-hour limit left"),
  and the pane's progress bar counts what is left.
- `/bonsai hide` and `/bonsai show` are now shortcuts for `style off` and `style auto`.
  If you hid the band in 1.0, Token Tree starts in `off`.

## [1.0.0] - 2026-12-08

The first public release.

### Added
- A bonsai above the prompt that moves through five seasons as you use your 5-hour plan limit,
  with the reset countdown beside it.
- `/bonsai`: a side pane with a large animated tree (falling leaves, snow), a progress bar,
  the reset time and a tip for the season.
- `/bonsai demo`: every season in about 30 seconds, without spending tokens.
- `/bonsai hide` and `/bonsai show`, remembered across sessions.
- A petal shower when the 5-hour window resets.
- A unique, stable tree shape for every person.
- A coloured text tree for the terminal.
- A fallback to the context window for accounts that report no plan limit.
- A clear message instead of a broken view when python3 is missing.
- `TOKEN_TREE_FAKE_PERCENT` to pin the tree at any percentage while developing.

[1.3.3]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.3.3
[1.3.2]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.3.2
[1.3.1]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.3.1
[1.3.0]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.3.0
[1.2.2]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.2.2
[1.2.1]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.2.1
[1.2.0]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.2.0
[1.1.1]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.1.1
[1.1.0]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.1.0
[1.0.0]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.0.0

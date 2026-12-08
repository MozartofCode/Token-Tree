# Changelog

All notable changes to Token Tree are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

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

[1.0.0]: https://github.com/MozartofCode/Token-Tree/releases/tag/token-tree--v1.0.0

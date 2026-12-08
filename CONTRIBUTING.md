# Contributing to Token Tree

Thanks for helping the bonsai grow! Bug reports, ideas and pull requests are all welcome.

## Ground rules

- **The logic lives in Python.** `engine/` holds everything the tree knows; `hooks/register.tsx`
  stays a thin shell that gathers numbers, calls the engine and draws its answer.
- **Standard library only.** Users should never need to `pip install` anything.
  The engine supports Python 3.9 and newer.
- **No network access.** The plugin declares no hosts and must keep it that way.
- **Calm by design.** New visuals should stay gentle: the tree rests, it never dies.

## Set up

```bash
git clone https://github.com/MozartofCode/Token-Tree.git
cd Token-Tree
```

There is nothing to install for the engine. For the shell's tests you need Claude Code.

## Test your change

```bash
python3 -m unittest discover -s tests -t .   # engine tests
claude plugin test .                         # shell tests
claude plugin validate .                     # manifest, hooks and type checks
```

## See your change

```bash
python3 scripts/preview.py && open preview.html   # every season side by side
claude --plugin-dir .                             # run your working copy, then /bonsai demo
TOKEN_TREE_FAKE_PERCENT=70 claude --plugin-dir .  # pin the tree at 70%
```

If you change how the tree looks, regenerate the README images too:

```bash
python3 scripts/make_assets.py
```

## Pull requests

1. Keep each pull request to one change, with tests for new behaviour.
2. Make sure all three test commands above pass.
3. Add a line under an "Unreleased" heading in [CHANGELOG.md](CHANGELOG.md).
4. If `TreeView` (in `types/index.d.ts`) changes shape, bump the `shape` tag of the `view`
   atom in `hooks/register.tsx`.

## Releasing (maintainers)

1. Bump `version` in `.claude-plugin/plugin.json` and move the changelog's "Unreleased" notes
   under the new version.
2. Commit, then tag with `claude plugin tag .` and push the tag: `git push --tags`.

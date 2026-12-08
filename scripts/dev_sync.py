"""Mirror the mod into a Claude Code mods folder so a running session hot-reloads it.

    python3 scripts/dev_sync.py ~/.claude/dev-mods/<session-id>

Only the files the mod needs are copied (manifest, hooks, types, engine);
tests, scripts and git data stay behind.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = [".claude-plugin/plugin.json", "hooks", "types", "engine", "LICENSE"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "types")  # engine-laid types


def sync(target_parent: Path) -> Path:
    target = target_parent.expanduser() / "token-tree"
    for part in PARTS:
        src, dst = ROOT / part, target / part
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=None if part == "types" else IGNORE)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(sync(Path(sys.argv[1])))

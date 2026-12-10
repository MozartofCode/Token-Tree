import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from datetime import datetime, timezone

from engine import bonsai

NOW_MS = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc).timestamp() * 1000

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"season", "percent", "left", "source", "label", "resetText", "tip", "svgBand",
        "svgPane", "textArt", "textLine", "statusLine", "bandText", "hoverText", "color", "chipColor", "chipColorLit",
        "moment", "alt"}

# The exact launcher the TypeScript shell uses.
LAUNCHER = ("import os,runpy,sys;sys.path.insert(0,os.environ['CLAUDE_PLUGIN_ROOT']);"
            "runpy.run_module('engine.bonsai',run_name='__main__')")


def run(request) -> tuple:
    out = io.StringIO()
    code = bonsai.main(io.StringIO(json.dumps(request)), out)
    return code, json.loads(out.getvalue())


class CliTests(unittest.TestCase):
    def test_full_view(self):
        code, view = run({"percent": 63, "source": "five_hour",
                          "resetsAt": "2026-12-08T11:12:30Z",
                          "now": NOW_MS, "seed": 7})
        self.assertEqual(code, 0)
        self.assertEqual(set(view), KEYS)
        self.assertEqual(view["season"], "autumn")
        self.assertEqual(view["label"], "Autumn · 37% of your 5-hour limit left")
        self.assertEqual(view["statusLine"], "🍂 37% ↻ 1h 12m")
        self.assertEqual(view["bandText"], "37% ↻ 1h 12m")
        self.assertRegex(view["chipColor"], r"^#[0-9a-f]{6}26$")
        self.assertTrue(view["chipColorLit"].startswith(view["color"]))
        self.assertEqual(view["hoverText"], "37% of your 5-hour limit left · resets in 1h 12m")
        self.assertIn("<title>37% of your 5-hour limit left · resets in 1h 12m</title>", view["svgBand"])
        self.assertEqual(view["left"], 37)
        self.assertIsNone(view["moment"])
        self.assertEqual(view["resetText"], "resets in 1h 12m")
        self.assertTrue(view["svgPane"].startswith("<svg"))
        self.assertIsInstance(view["textArt"][0][0]["text"], str)

    def test_context_fallback_has_no_reset(self):
        _, view = run({"percent": 20, "source": "context", "resetsAt": "2026-12-08T11:00:00Z"})
        self.assertEqual(view["label"], "Spring · 80% of your context window left")
        self.assertEqual(view["statusLine"], "🌸 80% of context left")
        self.assertEqual(view["resetText"], "")

    def test_no_reading_yet(self):
        _, view = run({})
        self.assertEqual(view["label"], "Waiting for Claude's first reply…")

    def test_demo_label(self):
        _, view = run({"percent": 30, "demo": True})
        self.assertEqual(view["label"], "Summer · 70% of your 5-hour limit left (demo)")
        self.assertIn("(demo)", view["textLine"])
        self.assertTrue(view["bandText"].endswith(" · demo"))

    def test_season_moment(self):
        _, view = run({"percent": 52, "previous": {"season": "summer", "percent": 48, "source": "five_hour"}})
        self.assertEqual(view["moment"], {"kind": "season",
                                          "text": "Your bonsai turned autumn 🍂 · 48% of your 5-hour limit left"})

    def test_reset_moment_celebrates(self):
        quiet = run({"percent": 3})[1]
        _, view = run({"percent": 3, "previous": {"season": "winter", "percent": 96, "source": "five_hour"}})
        self.assertEqual(view["moment"]["kind"], "reset")
        self.assertGreater(len(view["svgPane"]), len(quiet["svgPane"]))  # petal burst

    def test_unknown_source_defaults(self):
        _, view = run({"percent": 5, "source": "weekly"})
        self.assertEqual(view["source"], "five_hour")

    def test_fake_percent_env(self):
        with mock.patch.dict(os.environ, {"TOKEN_TREE_FAKE_PERCENT": "95"}):
            _, view = run({"percent": 10})
        self.assertEqual(view["season"], "winter")

    def test_bad_input(self):
        out = io.StringIO()
        self.assertEqual(bonsai.main(io.StringIO("[1,2]"), out), 1)
        self.assertIn("error", json.loads(out.getvalue()))
        out = io.StringIO()
        self.assertEqual(bonsai.main(io.StringIO('{"percent": "lots"}'), out), 1)
        out = io.StringIO()
        self.assertEqual(bonsai.main(io.StringIO("{not json"), out), 1)

    def test_output_is_ascii_so_any_console_can_carry_it(self):
        out = io.StringIO()
        bonsai.main(io.StringIO('{"percent": 10}'), out)
        text = out.getvalue()
        text.encode("ascii")  # Windows' cp1252 console cannot encode the emoji raw
        self.assertTrue(json.loads(text)["statusLine"].startswith("\U0001f338"))

    def test_launcher_end_to_end(self):
        env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)}
        env.pop("TOKEN_TREE_FAKE_PERCENT", None)
        proc = subprocess.run([sys.executable, "-I", "-c", LAUNCHER], cwd="/",
                              input='{"percent": 40}', capture_output=True,
                              text=True, env=env, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["season"], "summer")


if __name__ == "__main__":
    unittest.main()

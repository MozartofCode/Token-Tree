import unittest

from engine import health, render_text


def leaves(text: str) -> int:
    return sum(text.count(c) for c in "&%*")


class RenderTextTests(unittest.TestCase):
    def test_full_canopy_uses_every_leaf_slot(self):
        text = render_text.plain(render_text.art(health.compute(10)))
        slots = sum(row.count("@") for row in render_text.TEMPLATE)
        self.assertEqual(leaves(text), slots)

    def test_canopy_thins_and_goes_bare(self):
        mid = leaves(render_text.plain(render_text.art(health.compute(80))))
        bare = render_text.plain(render_text.art(health.compute(100)))
        self.assertLess(mid, sum(r.count("@") for r in render_text.TEMPLATE))
        self.assertEqual(leaves(bare), 0)
        self.assertIn("|", bare)       # the trunk stays

    def test_winter_snow_on_pot(self):
        self.assertIn("~", render_text.plain(render_text.art(health.compute(95))))

    def test_runs_carry_colours(self):
        rows = render_text.art(health.compute(10))
        colours = {c for row in rows for _, c in row}
        self.assertIn(health.compute(10).palette.leaf, colours)

    def test_deterministic(self):
        self.assertEqual(render_text.art(health.compute(66), 3), render_text.art(health.compute(66), 3))

    def test_bar_and_line(self):
        self.assertEqual(render_text.bar(0), "▱" * 10)
        self.assertEqual(render_text.bar(63), "▰" * 6 + "▱" * 4)
        self.assertEqual(render_text.bar(140), "▰" * 10)
        h = health.compute(63)
        self.assertEqual(render_text.line(h, health.label(h, "five_hour"), "resets in 1h 12m"),
                         "🍂 ▰▰▰▰▱▱▱▱▱▱ Autumn · 37% of your 5-hour limit left · resets in 1h 12m")
        self.assertEqual(render_text.line(h, "x", ""), "🍂 ▰▰▰▰▱▱▱▱▱▱ x")

    def test_status_whisper(self):
        h = health.compute(63)
        self.assertEqual(render_text.status(h, "five_hour", "1h 12m"), "🍂 37% ↻ 1h 12m")
        self.assertEqual(render_text.status(h, "five_hour", ""), "🍂 37%")
        self.assertEqual(render_text.status(h, "context", ""), "🍂 37% of context left")

    def test_sentence_for_hover(self):
        h = health.compute(63)
        self.assertEqual(render_text.sentence(h, "five_hour", "resets in 1h 12m"),
                         "37% of your 5-hour limit left · resets in 1h 12m")
        self.assertEqual(render_text.sentence(h, "context", ""), "37% of your context window left")
        self.assertEqual(render_text.status(health.compute(None), "five_hour", ""), "🌱 …")
        self.assertNotIn("Token Tree", render_text.sentence(health.compute(None), "five_hour", ""))


if __name__ == "__main__":
    unittest.main()

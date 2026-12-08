import unittest
from datetime import datetime, timezone

from engine import health


def ms(iso: str) -> float:
    return datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp() * 1000


class SeasonTests(unittest.TestCase):
    def test_bands(self):
        cases = {0: "spring", 24.9: "spring", 25: "summer", 49: "summer",
                 50: "autumn", 74.9: "autumn", 75: "late_autumn",
                 89.9: "late_autumn", 90: "winter", 100: "winter"}
        for pct, season in cases.items():
            self.assertEqual(health.compute(pct).season, season, pct)

    def test_over_100_is_clamped_but_reported(self):
        h = health.compute(130)
        self.assertEqual(h.percent, 100)
        self.assertEqual(h.raw_percent, 130)
        self.assertEqual(h.season, "winter")

    def test_negative_is_spring(self):
        self.assertEqual(health.compute(-5).percent, 0)

    def test_missing_reading(self):
        h = health.compute(None)
        self.assertFalse(h.has_reading)
        self.assertEqual(h.season, "spring")
        self.assertEqual(health.label(h, "five_hour"), "Waiting for Claude's first reply…")


class FoliageTests(unittest.TestCase):
    def test_full_until_half(self):
        self.assertEqual(health.foliage_for(0), 1.0)
        self.assertEqual(health.foliage_for(50), 1.0)

    def test_monotonic_decline(self):
        values = [health.foliage_for(p) for p in range(50, 101)]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertEqual(health.foliage_for(95), 0.0)

    def test_blossoms_only_in_spring(self):
        self.assertEqual(health.blossoms_for(0), 8)
        self.assertEqual(health.blossoms_for(30), 0)

    def test_falling_leaves_in_autumn_only(self):
        self.assertEqual(health.falling_for(20), 0)
        self.assertGreater(health.falling_for(60), 0)
        self.assertGreater(health.falling_for(85), health.falling_for(60))
        self.assertEqual(health.falling_for(100), 0)

    def test_snow_in_winter(self):
        self.assertTrue(health.compute(92).snow)
        self.assertFalse(health.compute(80).snow)


class ColourTests(unittest.TestCase):
    def test_stops_exact(self):
        self.assertEqual(health.leaf_color(0), "#8fd16a")
        self.assertEqual(health.leaf_color(100), "#8a6d5a")

    def test_mix_midpoint(self):
        self.assertEqual(health.mix("#000000", "#ffffff", 0.5), "#808080")

    def test_colors_are_valid_hex(self):
        for p in range(0, 101, 7):
            c = health.leaf_color(p)
            self.assertRegex(c, r"^#[0-9a-f]{6}$")


class CopyTests(unittest.TestCase):
    def test_label(self):
        self.assertEqual(health.label(health.compute(63), "five_hour"),
                         "Autumn · 37% of your 5-hour limit left")
        self.assertEqual(health.label(health.compute(12.5), "context"),
                         "Spring · 87.5% of your context window left")
        self.assertEqual(health.left(health.compute(130)), 0)

    def test_reset_text(self):
        now = ms("2026-12-08T10:00:00")
        self.assertEqual(health.reset_text("2026-12-08T11:12:30Z", now), "resets in 1h 12m")
        self.assertEqual(health.reset_text("2026-12-08T10:04:30+00:00", now), "resets in 4m")
        self.assertEqual(health.reset_text("2026-12-08T10:00:20Z", now), "resets any moment")
        self.assertEqual(health.reset_text(None, now), "")
        self.assertEqual(health.reset_text("garbage", now), "")

    def test_reset_short(self):
        now = ms("2026-12-08T10:00:00")
        self.assertEqual(health.reset_short("2026-12-08T11:12:30Z", now), "1h 12m")
        self.assertEqual(health.reset_short("2026-12-08T10:04:30Z", now), "4m")
        self.assertEqual(health.reset_short("2026-12-08T10:00:20Z", now), "<1m")
        self.assertEqual(health.reset_short(None, now), "")


if __name__ == "__main__":
    unittest.main()

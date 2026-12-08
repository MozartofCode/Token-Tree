import unittest

from engine import health, moments


def prev(season, percent, source="five_hour"):
    return {"season": season, "percent": percent, "source": source}


class MomentTests(unittest.TestCase):
    def test_no_previous_no_moment(self):
        self.assertIsNone(moments.detect(None, health.compute(80), "five_hour"))

    def test_same_season_is_quiet(self):
        self.assertIsNone(moments.detect(prev("autumn", 55), health.compute(60), "five_hour"))

    def test_every_forward_season_speaks(self):
        steps = [("spring", 20, 30, "summer"), ("summer", 45, 52, "autumn"),
                 ("autumn", 70, 77, "late_autumn"), ("late_autumn", 88, 91, "winter")]
        for old, before, now, new in steps:
            m = moments.detect(prev(old, before), health.compute(now), "five_hour")
            self.assertEqual(m["kind"], "season", new)
            self.assertIn(moments.SEASON_TEXT[new], m["text"])

    def test_winter_text(self):
        m = moments.detect(prev("late_autumn", 89), health.compute(92), "five_hour")
        self.assertEqual(m["text"], "Your bonsai is resting for winter ❄️ · 8% of your 5-hour limit left")

    def test_reset(self):
        m = moments.detect(prev("winter", 97), health.compute(2), "five_hour")
        self.assertEqual(m["kind"], "reset")

    def test_small_drop_is_not_a_reset(self):
        self.assertIsNone(moments.detect(prev("autumn", 60), health.compute(52), "five_hour"))

    def test_context_never_resets_but_has_seasons(self):
        self.assertIsNone(moments.detect(prev("winter", 95, "context"), health.compute(5), "context"))
        m = moments.detect(prev("summer", 49, "context"), health.compute(51), "context")
        self.assertIn("context window", m["text"])

    def test_source_switch_is_quiet(self):
        self.assertIsNone(moments.detect(prev("spring", 10, "context"), health.compute(80), "five_hour"))

    def test_no_reading_is_quiet(self):
        self.assertIsNone(moments.detect(prev("autumn", 60), health.compute(None), "five_hour"))

    def test_bad_previous_is_quiet(self):
        self.assertIsNone(moments.detect({"season": "x", "percent": "?", "source": "five_hour"},
                                         health.compute(60), "five_hour"))


if __name__ == "__main__":
    unittest.main()

import unittest
import xml.etree.ElementTree as ET

from engine import health, render_svg, tree

NS = "{http://www.w3.org/2000/svg}"


def circles(svg: str) -> int:
    return svg.count("<circle")


class RenderSvgTests(unittest.TestCase):
    def setUp(self):
        self.tree = tree.generate(7)

    def test_valid_xml_every_season_and_size(self):
        for pct in range(0, 101, 5):
            for size in ("pane", "band"):
                svg = render_svg.render(self.tree, health.compute(pct), size)
                root = ET.fromstring(svg)
                self.assertEqual(root.tag, NS + "svg")
                self.assertLess(len(svg), render_svg.SVG_LIMIT)

    def test_deterministic(self):
        h = health.compute(42)
        self.assertEqual(render_svg.render(self.tree, h), render_svg.render(self.tree, h))

    def test_band_is_still_and_transparent(self):
        svg = render_svg.render(self.tree, health.compute(70), "band")
        self.assertNotIn("<animate", svg)
        self.assertNotIn("tt-sky", svg)

    def test_pane_animates_autumn_and_winter(self):
        self.assertIn("animateTransform", render_svg.render(self.tree, health.compute(70)))
        self.assertIn('attributeName="cy"', render_svg.render(self.tree, health.compute(95)))

    def test_leaves_thin_out(self):
        full = circles(render_svg.render(self.tree, health.compute(30), "band"))
        thin = circles(render_svg.render(self.tree, health.compute(85), "band"))
        bare = circles(render_svg.render(self.tree, health.compute(100), "band"))
        self.assertGreater(full, thin)
        self.assertGreater(thin, bare)

    def test_celebrate_adds_petal_burst(self):
        h = health.compute(0)
        self.assertGreater(len(render_svg.render(self.tree, h, celebrate=True)),
                           len(render_svg.render(self.tree, h)))

    def test_alt_text(self):
        alt = render_svg.alt_text(health.compute(63), "of your 5-hour limit")
        self.assertEqual(alt, "Bonsai in autumn: leaves turning gold and orange, "
                              "a few drifting down. 37% of your 5-hour limit left.")


if __name__ == "__main__":
    unittest.main()

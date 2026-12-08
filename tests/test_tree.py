import unittest

from engine import tree


class TreeTests(unittest.TestCase):
    def test_deterministic_for_seed(self):
        self.assertEqual(tree.generate(7), tree.generate(7))

    def test_different_seeds_differ(self):
        self.assertNotEqual(tree.generate(1).trunk, tree.generate(2).trunk)

    def test_structure(self):
        b = tree.generate(3)
        self.assertEqual(len(b.branches), 5)
        self.assertEqual(len(b.pads), 6)        # one per branch + apex
        self.assertEqual(len(b.roots), 2)
        self.assertGreater(len(b.blobs()), 30)

    def test_trunk_starts_in_pot_and_rises(self):
        for seed in range(20):
            b = tree.generate(seed)
            self.assertEqual(b.trunk.points[0], tree.BASE)
            self.assertLess(b.trunk.points[-1][1], 65)

    def test_everything_inside_canvas(self):
        for seed in range(50):
            b = tree.generate(seed)
            for blob in b.blobs():
                self.assertGreater(blob.x - blob.r, 0, seed)
                self.assertLess(blob.x + blob.r, tree.WIDTH, seed)
                self.assertGreater(blob.y - blob.r, 0, seed)

    def test_ranks_in_unit_interval(self):
        for blob in tree.generate(9).blobs():
            self.assertGreaterEqual(blob.rank, 0)
            self.assertLess(blob.rank, 1)

    def test_taper_polygon_closes_both_sides(self):
        limb = tree.generate(4).trunk
        poly = tree.taper_polygon(limb)
        self.assertEqual(len(poly), 2 * len(limb.points))


if __name__ == "__main__":
    unittest.main()

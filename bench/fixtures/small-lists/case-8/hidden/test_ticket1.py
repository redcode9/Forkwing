import unittest

import terrain


class TrailTests(unittest.TestCase):
    def test_slope(self):
        a = terrain.Point("A", 3, 2, 20)
        b = terrain.Point("B", 6, 6, 8)
        self.assertAlmostEqual(terrain.distance(a, b, spatial=True), 13)
        self.assertEqual(terrain.distance(a, b, spatial=False), 5)
        c = terrain.Point("C", 4, 3, 21)
        self.assertAlmostEqual(terrain.distance(c, a, spatial=True), 3 ** 0.5)

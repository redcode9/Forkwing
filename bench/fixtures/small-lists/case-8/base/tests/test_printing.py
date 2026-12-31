import unittest

import cards
import terrain


class TrailTests(unittest.TestCase):
    def test_high_ground(self):
        points = [terrain.Point("A", 0, 0, 80), terrain.Point("B", 3, 4, 20)]
        self.assertEqual(cards.high_point(points), "A (80 m)")
        self.assertEqual(cards.leg(*points), "A to B: 5 m")
        self.assertEqual(terrain.descent(points), 60)

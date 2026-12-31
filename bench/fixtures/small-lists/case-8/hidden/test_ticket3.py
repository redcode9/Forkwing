import unittest

import terrain


class TrailTests(unittest.TestCase):
    def test_peaks(self):
        points = [terrain.Point("P", i, 0, h) for i, h in enumerate([7, 1, 4, 2, 5, 5, 2, 3, 0, 6])]
        self.assertEqual(terrain.peaks(points), [points[2], points[7]])
        self.assertEqual(terrain.peaks(points[:2]), [])
        self.assertEqual(terrain.peaks([]), [])

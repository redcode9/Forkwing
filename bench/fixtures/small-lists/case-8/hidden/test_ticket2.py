import unittest

import terrain


class TrailTests(unittest.TestCase):
    def test_noise(self):
        path = [terrain.Point("P", i, 0, h) for i, h in enumerate([5, 6, 8, 3, 6, 11])]
        self.assertEqual(terrain.ascent(path, minimum=3), 8)
        self.assertEqual(terrain.ascent(path, minimum=0), 11)
        self.assertEqual(terrain.ascent([], minimum=3), 0)
        with self.assertRaises(ValueError):
            terrain.ascent(path, minimum=-1)

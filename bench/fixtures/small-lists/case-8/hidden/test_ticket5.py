import unittest

import pace


class TrailTests(unittest.TestCase):
    def test_stops(self):
        self.assertEqual(pace.breaks(90, 30), [30, 60])
        self.assertEqual(pace.breaks(91, 30), [30, 60, 90])
        self.assertEqual(pace.breaks(0, 20), [])
        for args in [(-1, 30), (10, 0), (12, -1)]:
            with self.assertRaises(ValueError):
                pace.breaks(*args)

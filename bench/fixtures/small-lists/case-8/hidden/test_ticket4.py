import unittest

import pace


class TrailTests(unittest.TestCase):
    def test_slow(self):
        self.assertEqual(pace.walking_minutes(75, 4, speed=50), 2)
        self.assertEqual(pace.walking_minutes(61, 10, speed=60), 3)
        for speed in (0, -2):
            with self.assertRaises(ValueError):
                pace.walking_minutes(12, 1, speed=speed)

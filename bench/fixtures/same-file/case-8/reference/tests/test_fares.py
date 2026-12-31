import unittest

import fares


class FaresTests(unittest.TestCase):
    def test_two_legs(self):
        self.assertEqual(fares.single(2), 170)

    def test_day_limit(self):
        self.assertEqual(fares.capped_day([2, 2], 300), 300)
        self.assertEqual(fares.capped_day([], 300), 0)

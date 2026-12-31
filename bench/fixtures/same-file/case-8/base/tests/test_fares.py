import unittest

import fares


class FaresTests(unittest.TestCase):
    def test_two_legs(self):
        self.assertEqual(fares.single(2), 170)

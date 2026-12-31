import unittest

import postage


class ShippingTests(unittest.TestCase):
    def test_cubic(self):
        self.assertEqual(postage.billable(10, 11, 3, 2), 14)
        self.assertEqual(postage.billable(400, 10, 10, 10), 400)
        for args in [(0, 1, 1, 1), (2, -1, 3, 4), (5, 6, 0, 1), (1, 2, 3, -1)]:
            with self.assertRaises(ValueError):
                postage.billable(*args)

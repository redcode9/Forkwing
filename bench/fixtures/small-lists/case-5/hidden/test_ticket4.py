import unittest

import packing


class ShippingTests(unittest.TestCase):
    def test_skip_empty_bins(self):
        a = packing.Carton("A", 10, 50)
        b = packing.Carton("B", 15, 70)
        c = packing.Carton("C", 12, 70)
        self.assertEqual(packing.choose([a, b, c], 50, unavailable=["A"]), b)
        self.assertEqual(packing.choose([c, a, b], 50, unavailable=[]), a)
        self.assertIsNone(packing.choose([a, b, c], 51, unavailable=["C", "B"]))

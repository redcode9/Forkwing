import unittest

import dispatch
import packing


class ShippingTests(unittest.TestCase):
    def test_release(self):
        desk = dispatch.Collection()
        p = packing.Parcel("xy", "Kim", "local", 250)
        desk.add(p)
        self.assertEqual(desk.release("remote"), [])
        self.assertEqual(desk.release("local"), ["XY"])
        self.assertEqual(desk.spent(), 300)
        with self.assertRaises(ValueError):
            desk.add(p)

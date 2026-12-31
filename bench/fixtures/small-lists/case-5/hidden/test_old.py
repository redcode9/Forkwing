import unittest

import packing
import dispatch
import manifest
import labels


class ShippingTests(unittest.TestCase):
    def test_depot(self):
        parcel = packing.Parcel("ab cd567", "Lee", "regional", 501)
        desk = dispatch.Collection()
        desk.add(parcel)
        self.assertEqual(desk.send("ab cd567"), "ABCD-567")
        self.assertEqual(list(manifest.rows([parcel])), [("ABCD-567", "regional", 501, 535)])
        self.assertEqual(labels.address(parcel), "ABCD-567\nLEE\nREGIONAL 501g / 535c")

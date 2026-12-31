import unittest

import postage
import packing
import labels
import manifest


class ShippingTests(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(postage.weight_band(500), (1, 500))
        self.assertEqual(postage.headroom(501), 499)
        self.assertEqual(postage.combined_saving([250, 250], "local"), 300)

    def test_packing(self):
        box = packing.Carton("M", 40, 800)
        self.assertEqual(packing.pack(box, [300, 100]), 440)
        self.assertEqual(packing.padding(box, 400), 60)

    def test_batch(self):
        self.assertEqual(labels.batch([]), "")
        self.assertEqual(manifest.export([]), "tracking,zone,grams,cents\n")

    def test_signed(self):
        self.assertEqual(postage.charge(20, "remote", signed=True), 825)

    def test_bulky(self):
        self.assertEqual(postage.billable(50, 20, 10, 5), 200)

    def test_spaces(self):
        self.assertEqual(labels.tracking_text("123456", separator=" "), "1234 56")

    def test_stock(self):
        self.assertIsNone(packing.choose([packing.Carton("S", 4, 90)], 30, unavailable=["S"]))

    def test_duplicate(self):
        self.assertEqual(manifest.repeats(["a", "a", "b"]), {"a": 2})

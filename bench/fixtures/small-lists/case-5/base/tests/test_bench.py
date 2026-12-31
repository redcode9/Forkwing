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

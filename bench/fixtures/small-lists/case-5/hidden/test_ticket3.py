import unittest

import labels


class ShippingTests(unittest.TestCase):
    def test_scanner(self):
        self.assertEqual(labels.tracking_text("ab cd1234x", separator=" / "), "ABCD / 1234 / X")
        self.assertEqual(labels.tracking_text("ab cd1234", separator=""), "ABCD1234")
        self.assertEqual(labels.tracking_text("abcd", separator="."), "ABCD")

import unittest

import postage


class ShippingTests(unittest.TestCase):
    def test_signatures(self):
        self.assertEqual(postage.charge(500, "local", signed=True), 425)
        self.assertEqual(postage.charge(1001, "remote", signed=True), 995)
        self.assertEqual(postage.charge(501, "regional", signed=False), 535)

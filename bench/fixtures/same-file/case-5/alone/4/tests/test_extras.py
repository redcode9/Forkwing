import unittest

import extras


class ExtrasTests(unittest.TestCase):
    def test_repeated_rentals(self):
        self.assertEqual(extras.subtotal(["cot", "cot"], {"cot": 200}), 400)

    def test_restock_returned_gear(self):
        stock = {"cot": 3}
        self.assertEqual(extras.return_items(["cot", "mat"], stock), 2)
        self.assertEqual(stock, {"cot": 4, "mat": 1})

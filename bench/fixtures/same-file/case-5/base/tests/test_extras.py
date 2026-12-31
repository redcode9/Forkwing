import unittest

import extras


class ExtrasTests(unittest.TestCase):
    def test_repeated_rentals(self):
        self.assertEqual(extras.subtotal(["cot", "cot"], {"cot": 200}), 400)

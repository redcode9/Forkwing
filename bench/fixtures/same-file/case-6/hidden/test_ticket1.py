import unittest
import weights
from decimal import Decimal


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        value = weights.grams("12.00000000000000003")
        self.assertIsInstance(value, Decimal)
        self.assertEqual(value, Decimal("12.00000000000000003"))
        for text in ("NaN", "-3", "two"):
            with self.assertRaises(ValueError):
                weights.grams(text)

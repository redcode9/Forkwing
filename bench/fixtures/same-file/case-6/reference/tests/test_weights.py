import unittest
from decimal import Decimal

import weights


class WeightsTests(unittest.TestCase):
    def test_exact_weight(self):
        self.assertIsInstance(weights.grams("25.30"), Decimal)
        self.assertEqual(weights.grams("0.1"), Decimal("0.1"))
        self.assertEqual(weights.kilograms("500"), 0.5)
        with self.assertRaises(ValueError):
            weights.grams("salt")

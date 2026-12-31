import unittest

import weights


class WeightsTests(unittest.TestCase):
    def test_parse_weight(self):
        self.assertIsInstance(weights.grams("25.30"), float)
        self.assertEqual(weights.kilograms("500"), 0.5)

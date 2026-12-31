import unittest
import weights
import cards


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        self.assertIsInstance(weights.scaled_grams("3.25", 3), float)
        recipe = {"cocoa": "3.25"}
        self.assertEqual(cards.resize(recipe, 3), {"cocoa": 9.75})
        self.assertEqual(recipe, {"cocoa": "3.25"})
        with self.assertRaises(ValueError):
            weights.scaled_grams("4", -1)

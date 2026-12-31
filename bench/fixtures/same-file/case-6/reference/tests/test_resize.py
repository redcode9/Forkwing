import unittest

import cards
import weights


class ResizeTests(unittest.TestCase):
    def test_resize(self):
        self.assertEqual(cards.resize({"rye": "250", "salt": "5.5"}, 2), {"rye": 500.0, "salt": 11.0})
        with self.assertRaises(ValueError):
            weights.scaled_grams("15", 0)

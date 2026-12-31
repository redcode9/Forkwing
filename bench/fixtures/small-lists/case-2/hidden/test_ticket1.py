import unittest

import recipes


class KitchenTests(unittest.TestCase):
    def test_steps(self):
        self.assertEqual(recipes.scale(100, 3, 2, step=5), 70)
        self.assertEqual(recipes.scale(50, 2, 1, step=5), 25)
        self.assertEqual(recipes.scale(2, 4, 1, step=10), 10)
        for step in (0, -3):
            with self.assertRaises(ValueError):
                recipes.scale(12, 4, 1, step=step)

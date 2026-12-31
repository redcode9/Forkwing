import unittest

import recipes
import cards
import shopping


class KitchenTests(unittest.TestCase):
    def test_ordinary_portions(self):
        recipe = recipes.Recipe("Soup", 3, {"Rice": 100})
        self.assertEqual(recipes.portions(recipe, 2), {"Rice": 67})
        self.assertEqual(cards.prep(recipe, 2), "Soup (2)\nRice: 67 g")
        self.assertEqual(shopping.groceries([(recipe, 2)], {"rice": 10}), {"rice": 57})

import unittest
from datetime import date

import prices
import planning


class BasketTests(unittest.TestCase):
    def test_basket(self):
        quotes = [prices.Quote("tea", "Gate", 240, date(2025, 6, 4)),
                  prices.Quote("tea", "Elm", 220, date(2025, 6, 5))]
        self.assertEqual(prices.basket_cost(quotes, ["tea", "tea"]), 440)
        self.assertIsNone(prices.basket_cost(quotes, ["milk"]))
        self.assertEqual(planning.minimum_budget(quotes, {"tea": 3}, {"tea": 2}), 220)

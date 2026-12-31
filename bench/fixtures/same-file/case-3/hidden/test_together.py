import unittest
import prices
from datetime import date


class TogetherTests(unittest.TestCase):
    def test_request(self):
        old = prices.Quote("rice", "Mint", 80, date(2026, 1, 1))
        new = prices.Quote("rice", "Park", 95, date(2026, 1, 2))
        self.assertEqual(prices.basket_cost([new, old], ["rice"]), 80)

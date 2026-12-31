import unittest
import prices
from datetime import date


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        day = date(2024, 8, 1)
        rows = [prices.Quote("oil", "Smith", 450, day), prices.Quote("oil", "Bay", 315, day)]
        self.assertEqual(prices.basket_cost(rows, ["oil", "oil"]), 630)
        self.assertEqual(prices.basket_cost(rows, []), 0)
        self.assertIsNone(prices.basket_cost(rows, ["oil", "salt"]))

import unittest
from datetime import date

import prices


class PricesTests(unittest.TestCase):
    def test_recent_quotes_first(self):
        old = prices.Quote("rice", "Mint", 80, date(2026, 1, 1))
        new = prices.Quote("rice", "Park", 95, date(2026, 1, 2))
        self.assertEqual(prices.offers([old, new], "rice"), [new, old])

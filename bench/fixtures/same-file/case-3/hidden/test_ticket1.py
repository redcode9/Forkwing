import unittest
import prices
from datetime import date


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        old = prices.Quote("rice", "Mint", 80, date(2026, 1, 1))
        new = prices.Quote("rice", "Park", 95, date(2026, 1, 2))

        tie = prices.Quote("rice", "Lake", 95, new.day)
        rows = [old, new, tie]
        self.assertEqual(prices.offers(rows, "rice"), [tie, new, old])
        self.assertEqual(rows, [old, new, tie])

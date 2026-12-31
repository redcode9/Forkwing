import unittest
from datetime import date
import prices
import history


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        old = prices.Quote("rice", "Mint", 80, date(2026, 1, 1))
        new = prices.Quote("rice", "Park", 95, date(2026, 1, 2))
        self.assertEqual(history.on_day([new, old], old.day), [old])

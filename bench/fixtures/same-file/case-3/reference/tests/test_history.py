import unittest
from datetime import date

import history
import prices


class HistoryTests(unittest.TestCase):
    def test_empty_notebook(self):
        self.assertEqual(history.by_day([]), {})

    def test_exact_day(self):
        saturday = date(2026, 8, 8)
        row = prices.Quote("eggs", "Hill", 310, saturday)
        self.assertEqual(history.on_day([row], saturday), [row])
        self.assertEqual(history.on_day([row], date(2026, 8, 7)), [])

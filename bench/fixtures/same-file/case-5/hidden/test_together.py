import unittest
import stays
from datetime import date


class TogetherTests(unittest.TestCase):
    def test_holiday_checkout(self):
        start, end = date(2026, 12, 22), date(2026, 12, 25)
        holidays = {date(2026, 12, 24), end}
        self.assertEqual(stays.peak_charge(start, end, holidays, 1750), 1750)

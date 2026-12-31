import unittest
from datetime import date

import stays


class PeakCharges(unittest.TestCase):
    def test_holiday_weekend(self):
        friday = date(2026, 7, 3)
        sunday = date(2026, 7, 5)
        holidays = {friday, date(2026, 7, 4), sunday}
        self.assertEqual(stays.peak_charge(friday, sunday, holidays, 1200), 2400)

    def test_regular_nights(self):
        start = date(2026, 7, 6)
        self.assertEqual(stays.peak_charge(start, date(2026, 7, 8), set(), 1200), 0)

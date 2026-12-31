import unittest
from datetime import date

import stays


class StaysTests(unittest.TestCase):
    def test_checkout_on_calendar(self):
        day = date(2026, 8, 1)
        self.assertEqual(stays.stay_dates(day, day), [day])
        self.assertEqual(stays.lodging(day, date(2026, 8, 3), 8000), 16000)

    def test_same_day_turnover(self):
        first, change, last = (date(2026, 8, d) for d in (4, 6, 9))
        self.assertFalse(stays.overlaps((first, change), (change, last)))
        self.assertEqual(stays.night_count(change, last), 3)

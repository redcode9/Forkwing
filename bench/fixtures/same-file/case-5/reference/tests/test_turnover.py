import unittest
from datetime import date

import bookings
import turnover


class TurnoverTests(unittest.TestCase):
    def test_no_departures(self):
        self.assertEqual(turnover.staff_minutes([], date.today()), 0)

    def test_shift_length(self):
        with self.assertRaises(ValueError):
            turnover.crew_size([], date.today(), 0)
        self.assertEqual(turnover.crew_size([], date.today(), 60), 0)

    def test_two_departures(self):
        day = date(2025, 3, 10)
        visits = [bookings.Booking("Pat", cabin, date(2025, 3, 8), day)
                  for cabin in ("Maple", "Birch")]
        self.assertEqual(turnover.crew_size(visits, day, 60), 2)

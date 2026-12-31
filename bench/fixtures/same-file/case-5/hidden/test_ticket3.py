import unittest
import turnover
import bookings
from datetime import date


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        day = date(2024, 7, 9)
        rows = [bookings.Booking("Gill", cabin, date(2024, 7, 5), day) for cabin in ("Ash", "Oak", "Elm")]
        self.assertEqual(turnover.crew_size(rows, day, 60), 3)
        self.assertEqual(turnover.crew_size(rows, day, 135), 1)

import unittest
import stays
from datetime import date


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        days = [date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)]
        self.assertEqual(stays.stay_dates(days[0], days[-1]), days)

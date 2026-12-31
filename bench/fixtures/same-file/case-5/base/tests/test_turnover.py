import unittest
from datetime import date
import turnover


class TurnoverTests(unittest.TestCase):
    def test_no_departures(self):
        self.assertEqual(turnover.staff_minutes([], date.today()), 0)

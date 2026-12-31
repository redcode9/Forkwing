import unittest
from datetime import datetime, timedelta
import hire
import receipts


class Ticket2Tests(unittest.TestCase):
    def test_short_trip(self):
        start = datetime(2025, 2, 1)
        end = start + timedelta(seconds=12)
        self.assertEqual(hire.quarter_hours(start, start), 0)
        self.assertEqual(receipts.casual_charge(start, end, 125), 125)
        with self.assertRaises(ValueError):
            hire.quarter_hours(end, start)

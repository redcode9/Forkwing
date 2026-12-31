import unittest
from datetime import datetime, timedelta

import hire
import receipts


class RideTiming(unittest.TestCase):
    def test_partial_minute(self):
        start = datetime(2026, 4, 12, 8)
        end = start + timedelta(seconds=61)
        self.assertEqual(hire.elapsed(start, end), 61)
        self.assertEqual(receipts.duration(start, end), "2 min")
        self.assertEqual(hire.elapsed(end, end), 0)

    def test_reversed(self):
        now = datetime.now()
        with self.assertRaises(ValueError):
            hire.elapsed(now, now - timedelta(seconds=5))

    def test_member_allowance(self):
        start = datetime(2026, 4, 12, 8)
        end = start + timedelta(minutes=31, seconds=30)
        self.assertEqual(hire.time_charge(start, end, rate=8, allowance=30), 16)

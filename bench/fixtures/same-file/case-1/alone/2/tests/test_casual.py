import unittest
from datetime import datetime, timedelta

import hire
import receipts


class CasualTariff(unittest.TestCase):
    def test_boundary(self):
        start = datetime(2026, 1, 1, 9)
        end = start + timedelta(minutes=15)
        self.assertEqual(hire.quarter_hours(start, end), 1)
        self.assertEqual(receipts.casual_charge(start, end + timedelta(seconds=1), 80), 160)

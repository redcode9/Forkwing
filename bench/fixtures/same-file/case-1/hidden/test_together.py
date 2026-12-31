import unittest
from datetime import datetime, timedelta
import receipts


class TogetherTests(unittest.TestCase):
    def test_tariff(self):
        start = datetime(2025, 5, 1, 12)
        self.assertEqual(receipts.casual_charge(start, start + timedelta(minutes=22), 90), 180)

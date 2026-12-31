import unittest
from datetime import datetime, timedelta
import hire


class Ticket1Tests(unittest.TestCase):
    def test_fraction(self):
        start = datetime(2025, 1, 5)
        self.assertEqual(hire.elapsed(start, start + timedelta(seconds=74.1)), 75)

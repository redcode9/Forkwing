import unittest
import retention
from datetime import date


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        start = date(2024, 2, 24)
        self.assertEqual(retention.extend_until(start, date(2024, 4, 1)), date(2024, 3, 9))
        self.assertEqual(retention.extend_until(start, date(2024, 3, 4)), date(2024, 3, 4))

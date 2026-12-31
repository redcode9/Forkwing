import unittest
import service
from datetime import datetime


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        a, b, c = [datetime(2025, 5, 9, h) for h in (9, 10, 11)]
        times = [a, b, c, c]
        self.assertEqual(service.cancel_window(times, b, c), [a, c, c])
        self.assertEqual(times, [a, b, c, c])

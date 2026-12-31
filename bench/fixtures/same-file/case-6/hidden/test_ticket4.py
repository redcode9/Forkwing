import unittest
import schedule
from datetime import datetime


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        start = datetime(2026, 1, 4, 23, 45)
        self.assertEqual(schedule.ready_at(start, [("mix", 5), ("rise", 90)]), datetime(2026, 1, 5, 1, 20))
        with self.assertRaises(ValueError):
            schedule.ready_at(start, [("rest", -10)])

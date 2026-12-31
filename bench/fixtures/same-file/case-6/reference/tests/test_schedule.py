import unittest
from datetime import datetime

import schedule


class ScheduleTests(unittest.TestCase):
    def test_minutes_per_stage(self):
        self.assertEqual(schedule.total_minutes([("rest", 20)]), 20)

    def test_finish_after_mixing(self):
        start = datetime(2026, 8, 2, 9)
        self.assertEqual(schedule.ready_at(start, [("mix", 5)]), datetime(2026, 8, 2, 9, 5))

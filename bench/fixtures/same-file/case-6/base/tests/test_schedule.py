import unittest
from datetime import datetime

import schedule


class ScheduleTests(unittest.TestCase):
    def test_minutes_per_stage(self):
        self.assertEqual(schedule.total_minutes([("rest", 20)]), 20)

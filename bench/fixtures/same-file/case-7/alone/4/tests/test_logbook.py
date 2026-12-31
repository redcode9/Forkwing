import unittest
from datetime import date

import chores
import logbook


class LogbookTests(unittest.TestCase):
    def test_empty_log(self):
        self.assertEqual(logbook.total([], "Ana"), 0)

    def test_distinct_work_dates(self):
        task = chores.Task("Sweep", "Hall", 5, 1)
        morning = logbook.Entry("Ana", task, date(2025, 10, 4))
        evening = logbook.Entry("Ana", task, date(2025, 10, 4))
        self.assertEqual(logbook.active_days([morning, evening], "Ana"), 1)
        self.assertEqual(logbook.active_days([morning], "Sam"), 0)

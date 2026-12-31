import unittest
import logbook
import chores
from datetime import date


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        task = chores.Task("Bins", "Porch", 3, 1)
        rows = [logbook.Entry(name, task, date(2026, 5, d))
                for name, d in [("Dee", 2), ("Dee", 2), ("Dee", 3), ("Jo", 4)]]
        self.assertEqual(logbook.active_days(rows, "Dee"), 2)

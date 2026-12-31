import unittest
import sheets
from entries import Entry


class Ticket6(unittest.TestCase):
    def test_ties(self):
        log = [Entry("2026-02-03", "X", "10:00", "11:00", True),
               Entry("2026-02-01", "X", "10:00", "10:30", True),
               Entry("2026-02-01", "Y", "11:00", "11:30", False),
               Entry("2026-02-02", "Y", "12:00", "12:05", True)]
        self.assertEqual(sheets.busiest_days(log), ["2026-02-01", "2026-02-03"])
        self.assertEqual(sheets.busiest_days([]), [])

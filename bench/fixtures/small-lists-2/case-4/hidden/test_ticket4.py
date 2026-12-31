import unittest
import sheets
from entries import Entry


class Ticket4(unittest.TestCase):
    def test_breaks(self):
        d = "2026-08-03"
        log = [Entry(d, "B", "11:00", "11:30"), Entry(d, "A", "08:00", "09:00"),
               Entry("2026-08-04", "A", "09:30", "09:45"), Entry(d, "C", "11:30", "12:00")]
        self.assertEqual(sheets.breaks(log, d), [("09:00", "11:00")])
        self.assertEqual(sheets.breaks([], d), [])

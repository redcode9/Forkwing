import unittest
import billing
import clock
import entries
import exchange
import sheets
from entries import Entry

DAY = "2026-03-10"


class WorkflowTests(unittest.TestCase):
    def test_adjacency(self):
        log = []
        entries.record(log, Entry(DAY, "Kim", "09:00", "09:15"))
        entries.record(log, Entry(DAY, "Mo", "09:15", "10:00"))
        self.assertEqual(entries.total(log), 60)
        with self.assertRaises(ValueError):
            entries.record(log, Entry(DAY, "Mo", "09:10", "09:20"))

    def test_invoice(self):
        log = [Entry(DAY, "Lee", "08:00", "08:30"),
               Entry(DAY, "Lee", "09:00", "10:00", False)]
        self.assertEqual(billing.revenue(log, {"Lee": 501}), 251)
        self.assertEqual(sheets.by_day(log), {DAY: 90})

    def test_exchange(self):
        item = Entry(DAY, "Art, Inc", "09:00", "10:30", False)
        self.assertEqual(exchange.import_csv(exchange.export_csv([item])), [item])
        self.assertIn("(internal)", sheets.line(item))

    def test_bad_times(self):
        for value in ["24:00", "1:00", "10:75"]:
            with self.assertRaises(ValueError):
                clock.minutes(value)

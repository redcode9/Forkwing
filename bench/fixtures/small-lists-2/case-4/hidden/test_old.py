import unittest
from billing import invoice, breakdown
from sheets import day_sheet
from entries import Entry, total


class ExistingWorkflow(unittest.TestCase):
    def test_exact_minutes(self):
        day = "2025-02-10"
        log = [Entry(day, "Luz", "11:00", "11:07"), Entry(day, "Luz", "12:01", "12:05", False)]
        self.assertEqual(total(log), 11)
        self.assertEqual(invoice(log, "Luz", 600)["cents"], 70)
        self.assertEqual(breakdown(log, "Luz"), [(day, "11:00", 7)])
        self.assertIn("Total 0h 11m", day_sheet(log, day))

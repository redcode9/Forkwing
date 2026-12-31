import unittest
import billing
from entries import Entry


class Ticket5(unittest.TestCase):
    def test_credit(self):
        log = [Entry("2026-01-03", name, start, end, flag) for name, start, end, flag in
               [("A", "09:00", "09:30", True), ("B", "10:00", "11:00", True),
                ("A", "12:00", "12:30", False)]]
        self.assertEqual(billing.balance(log, "A", 501, 300), -49)
        with self.assertRaises(ValueError):
            billing.balance(log, "B", 600, -1)

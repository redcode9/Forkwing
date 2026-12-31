import unittest
import entries


class Ticket3(unittest.TestCase):
    def test_division(self):
        item = entries.Entry("2025-01-03", "Sal", "10:00", "11:00", False)
        a, b = entries.split(item, "10:40")
        self.assertEqual((a.start, a.end, b.start, b.end), ("10:00", "10:40", "10:40", "11:00"))
        for part in (a, b):
            self.assertEqual((part.day, part.client, part.billable), ("2025-01-03", "Sal", False))
        for at in ("10:00", "11:00", "12:00"):
            with self.assertRaises(ValueError):
                entries.split(item, at)

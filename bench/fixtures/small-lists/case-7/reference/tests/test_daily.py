import unittest

import notices
import audit
from loans import Loan


class LibraryTests(unittest.TestCase):
    def test_due_today(self):
        loan = Loan("Q", "Ana", "disc", "2025-03-04")
        self.assertEqual(notices.upcoming([loan], "2025-03-04", 2), ["Q due 2025-03-04"])
        self.assertEqual(notices.overdue([loan], "2025-03-04"), [])
        self.assertEqual(audit.late_codes([loan], "2025-03-05"), ["Q"])

    def test_mail(self):
        self.assertEqual(notices.by_reader([Loan("Q", "Bo", "book", "2026-01-01")]), {"Bo": ["Q"]})

    def test_empty_calendar(self):
        self.assertEqual(audit.due_counts([], "2026-04-30", 1), {"2026-04-30": 0})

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

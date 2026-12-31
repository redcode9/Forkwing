import unittest
from datetime import date

import loans


class LoansTests(unittest.TestCase):
    def test_overdue_days(self):
        self.assertEqual(loans.days_late(date(2026, 1, 1), date(2026, 1, 3)), 2)

    def test_extend_on_due_date(self):
        due = date(2026, 5, 1)
        self.assertEqual(loans.renew(due, due, 7), date(2026, 5, 8))

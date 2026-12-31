import unittest
from datetime import date

import loans


class LoansTests(unittest.TestCase):
    def test_overdue_days(self):
        self.assertEqual(loans.days_late(date(2026, 1, 1), date(2026, 1, 3)), 2)

import unittest
from datetime import date
import loans


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        due = date(2024, 2, 28)
        self.assertEqual(loans.renew(due, date(2024, 2, 24), 2), date(2024, 3, 1))
        self.assertIsNone(loans.renew(due, date(2024, 3, 1), 2))

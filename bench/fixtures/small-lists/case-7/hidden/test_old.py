import unittest

import audit
import catalog
import loans
import notices


class LibraryTests(unittest.TestCase):
    def test_ordinary_book(self):
        copy = catalog.Copy("S", "Maps", "Ed")
        desk = loans.Desk([copy])
        self.assertEqual(desk.available("Ed"), [])
        self.assertEqual(desk.available("map"), [copy])
        loan = desk.borrow("S", "Jo", "2026-01-01")
        self.assertEqual(loan.due, "2026-01-22")
        self.assertEqual(notices.checkout_line("Maps", "2026-01-01", "book"), "Maps due 2026-01-22")
        self.assertEqual(audit.debtors(desk, "2026-01-25"), {"Jo": 30})
        self.assertEqual(desk.checkin("S", "2026-01-25"), 30)

import unittest

import catalog
import holds
import loans
import policy


class LibraryTests(unittest.TestCase):
    def test_queued_checkout(self):
        desk = loans.Desk([catalog.Copy("A", "Sail", "Lin")])
        desk.holds.request("A", "Jo")
        with self.assertRaises(ValueError):
            desk.borrow("A", "Ed", "2026-03-01")
        desk.borrow("A", "Jo", "2026-03-01")
        self.assertEqual(desk.holds.waiting("A"), [])
        self.assertEqual(desk.available("Sail"), [])

    def test_repeated_hold(self):
        line = holds.Holds()
        self.assertEqual(line.request("D", "Kim"), 1)
        self.assertEqual(line.request("D", "Kim"), 1)
        self.assertEqual(line.waiting("D"), ["Kim"])

    def test_leap_year(self):
        self.assertEqual(policy.due_date("2024-02-22", "disc"), "2024-02-29")

    def test_holiday(self):
        self.assertEqual(policy.due_date("2025-04-01", "book", closed=["2025-04-22"]), "2025-04-23")

    def test_short_grace(self):
        self.assertEqual(policy.fine("book", "2026-05-01", "2026-05-03", grace=1), 10)

    def test_title_spaces(self):
        copy = catalog.Copy("1", "Sea  Life", "T")
        self.assertEqual(catalog.search([copy], "sea life"), [copy])

    def test_filing(self):
        self.assertEqual(catalog.sort_title("The River"), "river")

    def test_let_next_pass(self):
        queue = holds.Holds()
        queue.request("B", "Lee")
        queue.request("B", "Sam")
        queue.defer("B", "Lee")
        self.assertEqual(queue.first("B"), "Sam")

    def test_close_account(self):
        line = holds.Holds()
        line.request("C", "A")
        self.assertEqual(line.cancel_all("A"), ["C"])

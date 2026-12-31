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

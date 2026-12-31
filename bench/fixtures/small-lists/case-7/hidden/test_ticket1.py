import unittest

import policy


class LibraryTests(unittest.TestCase):
    def test_closures(self):
        dates = ["2025-12-27", "2025-12-31", "2026-01-01"]
        self.assertEqual(policy.due_date("2025-12-24", "disc", closed=dates), "2026-01-02")
        self.assertEqual(policy.due_date("2025-12-24", "disc", closed=dates[:1]), "2025-12-31")

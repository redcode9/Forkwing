import unittest

import journal


class TrailTests(unittest.TestCase):
    def test_consecutive(self):
        days = ["2024-03-01", "2024-02-28", "2024-02-29", "2024-03-01", "2024-03-05", "2024-03-04"]
        walks = [journal.Walk(day, "Loop", 15) for day in days]
        self.assertEqual(journal.longest_streak(walks), 3)
        self.assertEqual(journal.longest_streak(walks[:1]), 1)
        self.assertEqual(journal.longest_streak([]), 0)

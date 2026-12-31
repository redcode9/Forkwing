import unittest

import audit
from loans import Loan


class LibraryTests(unittest.TestCase):
    def test_tally(self):
        items = [Loan(str(i), "Mo", "disc", d) for i, d in enumerate(
            ["2024-02-27", "2024-02-29", "2024-02-29", "2024-03-01", "2024-03-02"])]
        self.assertEqual(audit.due_counts(items, "2024-02-28", 3),
                         {"2024-02-28": 0, "2024-02-29": 2, "2024-03-01": 1})
        self.assertEqual(audit.due_counts(items, "2024-02-28", 0), {})
        with self.assertRaises(ValueError):
            audit.due_counts([], "2024-02-28", -1)

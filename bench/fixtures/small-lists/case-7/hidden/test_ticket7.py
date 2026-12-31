import unittest

import notices
from loans import Loan


class LibraryTests(unittest.TestCase):
    def test_grouped(self):
        items = [Loan("B", "Jo", "book", "2026-02-01"), Loan("C", "Jo", "book", "2026-01-30"),
                 Loan("A", "Jo", "book", "2026-02-01"), Loan("D", "Yu", "disc", "2026-01-20")]
        self.assertEqual(notices.by_reader(items), {"Jo": ["C", "A", "B"], "Yu": ["D"]})
        self.assertEqual(notices.by_reader([]), {})

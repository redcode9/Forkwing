import unittest

import policy


class LibraryTests(unittest.TestCase):
    def test_waived_days(self):
        self.assertEqual(policy.fine("disc", "2026-02-26", "2026-03-02", grace=1), 75)
        self.assertEqual(policy.fine("book", "2026-03-01", "2026-03-03", grace=3), 0)
        with self.assertRaises(ValueError):
            policy.fine("book", "2026-03-01", "2026-03-01", grace=-1)

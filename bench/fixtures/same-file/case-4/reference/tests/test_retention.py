import unittest
from datetime import date

import retention


class RetentionTests(unittest.TestCase):
    def test_standard_collection_period(self):
        self.assertEqual(retention.deadline(date(2026, 3, 1)), date(2026, 3, 8))

    def test_early_request_keeps_deadline(self):
        start = date(2026, 3, 1)
        self.assertEqual(retention.extend_until(start, start), date(2026, 3, 8))

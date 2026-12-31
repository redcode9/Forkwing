import unittest
from datetime import date

import retention


class RetentionTests(unittest.TestCase):
    def test_standard_collection_period(self):
        self.assertEqual(retention.deadline(date(2026, 3, 1)), date(2026, 3, 8))

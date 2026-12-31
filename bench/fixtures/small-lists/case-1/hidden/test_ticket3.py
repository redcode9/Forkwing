import unittest

import slips


class WorkshopTests(unittest.TestCase):
    def test_group(self):
        self.assertEqual(slips.group_estimate("city", 31, 3), "3 x city / 31 min / $12.00")
        self.assertEqual(slips.group_estimate("cargo", 30, 1), "1 x cargo / 30 min / $5.50")
        for count in (0, -2):
            with self.assertRaises(ValueError):
                slips.group_estimate("city", 30, count)

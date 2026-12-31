import unittest
import bench
from intake import Roll, open_job


class Ticket3(unittest.TestCase):
    def test_sheets(self):
        a = open_job("Q", [Roll("2", "mono", 5), Roll("1", "slide", 1)])
        b = open_job("M", [Roll("7", "mono", 0), Roll("8", "mono", 4)])
        self.assertEqual(bench.sheet_count([a, b], 4), 4)
        for size in [0, -2]:
            with self.assertRaises(ValueError):
                bench.sheet_count([], size)

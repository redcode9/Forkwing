import unittest
import table
from fixtures import Match


class Ticket7(unittest.TestCase):
    def test_scoring(self):
        s = [Match(1, "Z", "C", 2, 0), Match(2, "A", "Z", 3, 1)]
        self.assertEqual(table.top_attack(s), ["A", "Z"])
        self.assertEqual(table.top_attack([]), [])

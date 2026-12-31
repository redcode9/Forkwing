import unittest
import table
from fixtures import Match


class Ticket6(unittest.TestCase):
    def test_past_table(self):
        s = [Match(2, "C", "A", 6, 0), Match(1, "A", "B", 1, 0)]
        self.assertEqual([(r.team, r.points) for r in table.as_of(s, 1)], [("A", 3), ("B", 0)])
        self.assertEqual(table.as_of(s, 0), [])

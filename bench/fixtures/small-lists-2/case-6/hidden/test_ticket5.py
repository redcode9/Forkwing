import unittest
import noticeboard
from fixtures import Match


class Ticket5(unittest.TestCase):
    def test_round(self):
        s = [Match(1, "A", "B", 2, 1), Match(1, "C", "D", 1, 4), Match(2, "A", "C", 2, 1)]
        self.assertEqual(noticeboard.goal_total(s, 1), 8)
        self.assertEqual(noticeboard.goal_total(s, 3), 0)

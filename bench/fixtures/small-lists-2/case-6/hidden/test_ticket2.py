import unittest
import fixtures
from fixtures import Match


class Ticket2(unittest.TestCase):
    def test_rivals(self):
        a = Match(1, "A", "B", 0, 0)
        b = Match(3, "B", "A", 0, 1)
        other = Match(2, "C", "A", 1, 1)
        games = list(fixtures.meetings([b, other, a], "A", "B"))
        self.assertEqual(len(games), 2)
        self.assertIs(games[0], a)
        self.assertIs(games[1], b)

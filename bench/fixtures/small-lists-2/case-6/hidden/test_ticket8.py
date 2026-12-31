import unittest
import scoring
from fixtures import Match


class Ticket8(unittest.TestCase):
    def test_opposing_side(self):
        game = Match(2, "Stars", "Moons", 0, 0)
        self.assertEqual(scoring.opponent(game, "Moons"), "Stars")
        self.assertEqual(scoring.opponent(game, "Stars"), "Moons")
        with self.assertRaises(KeyError):
            scoring.opponent(game, "Suns")

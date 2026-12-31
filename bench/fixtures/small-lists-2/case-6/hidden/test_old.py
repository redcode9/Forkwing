import unittest
from fixtures import Match
from table import standings
from form import points_history, form_string
from noticeboard import match_slip, team_card


class ExistingWorkflow(unittest.TestCase):
    def test_leaderboard(self):
        a = Match(1, "Red", "Tan", 0, 1)
        b = Match(2, "Tan", "Red", 2, 2)
        season = [b, a]
        self.assertEqual([(r.team, r.points) for r in standings(season)], [("Tan", 4), ("Red", 1)])
        self.assertEqual(points_history(season, "Tan"), [(1, 3), (2, 4)])
        self.assertEqual(form_string(season, "Red"), "LD")
        self.assertIn("Tan +3", match_slip(a))
        self.assertIn("Points: 4", team_card(season, "Tan"))

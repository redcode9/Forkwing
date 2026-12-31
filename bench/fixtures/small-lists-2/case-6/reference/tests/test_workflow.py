import unittest
import fixtures
import form
import noticeboard
import scoring
import table
from fixtures import Match

OPENER = Match(1, "Foxes", "Owls", 2, 1)
RETURN = Match(2, "Owls", "Foxes", 0, 0)


class WorkflowTests(unittest.TestCase):
    def test_reverse(self):
        self.assertEqual(OPENER.score_for("Owls"), (1, 2))
        self.assertEqual(scoring.winner(OPENER), "Foxes")
        self.assertIsNone(scoring.winner(RETURN))
        with self.assertRaises(KeyError):
            OPENER.score_for("Newts")

    def test_duplicate(self):
        season = [OPENER]
        with self.assertRaises(ValueError):
            fixtures.record(season, Match(1, "Newts", "Foxes", 0, 1))
        self.assertEqual(len(season), 1)

    def test_points(self):
        season = [RETURN, OPENER]
        self.assertEqual(table.position(season, "Foxes"), 1)
        self.assertEqual(form.form_string(season, "Owls"), "LD")
        self.assertEqual(form.clean_sheets(season, "Owls"), [2])
        self.assertIs(form.biggest_win(season, "Foxes"), OPENER)

    def test_display(self):
        self.assertIn("Foxes 2-1 Owls", noticeboard.results_page([OPENER], 1))
        self.assertEqual(noticeboard.ladder([]), [])

    def test_exhibition(self):
        self.assertEqual(scoring.points(5, 0, win=5), 5)

    def test_no_rival(self):
        self.assertEqual(fixtures.meetings([OPENER], "Owls", "Lions"), [])

    def test_short_form(self):
        self.assertEqual(form.form_string([OPENER], "Foxes", last=4), "W")

    def test_no_losses(self):
        self.assertEqual(form.unbeaten([OPENER, RETURN], "Foxes"), 2)

    def test_goalless(self):
        self.assertEqual(noticeboard.goal_total([RETURN], 2), 0)

    def test_final_round(self):
        self.assertEqual(table.as_of([OPENER, RETURN], 2)[0].points, 4)

    def test_best_attack(self):
        self.assertEqual(table.top_attack([OPENER]), ["Foxes"])

    def test_visitor(self):
        self.assertEqual(scoring.opponent(OPENER, "Foxes"), "Owls")

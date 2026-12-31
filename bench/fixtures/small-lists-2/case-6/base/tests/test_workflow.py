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

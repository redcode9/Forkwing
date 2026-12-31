import unittest
import register
import reports
import roster
import season
import seating
from roster import Singer


class WorkflowTests(unittest.TestCase):
    def test_apologies(self):
        s = register.start("Mon", [Singer("Bo", "bass")])
        register.excuse(s, "Bo")
        self.assertEqual(reports.missing(s), [])
        register.arrive(s, "Bo")
        self.assertEqual(reports.headcounts(s)["bass"], 1)
        register.clear(s, "Bo")
        self.assertEqual(reports.missing(s), ["Bo"])

    def test_import_list(self):
        people = roster.read_roster(["Ada\tALTO", "", "Nia\tbass"])
        self.assertEqual(roster.names(people), ["Ada", "Nia"])
        with self.assertRaises(ValueError):
            register.start("Sat", people + people)

    def test_front_row(self):
        s = register.start("Wed", [Singer("Sue", "alto"), Singer("Al", "alto")])
        register.arrive(s, "Al")
        register.arrive(s, "Sue")
        self.assertEqual(seating.chair_count(s, 3), 3)
        self.assertEqual(seating.seat_labels(s, 3)[0], ("alto", 1, 1, "Sue"))

    def test_regulars(self):
        s = register.start("Sun", [Singer("Ed", "tenor")])
        register.arrive(s, "Ed")
        self.assertEqual(season.perfect_attendance([s]), ["Ed"])
        self.assertEqual(season.busiest([s]), ["Sun"])

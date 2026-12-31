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

    def test_voice_list(self):
        self.assertEqual(roster.names([], part="bass"), [])

    def test_absent(self):
        s = register.start("Sat", [Singer("Mo", "alto")])
        register.excuse(s, "Mo")
        self.assertEqual(reports.apologies(s), "Mo")

    def test_understaffed(self):
        s = register.start("Fri", [])
        self.assertEqual(reports.short_parts(s, 2), list(roster.PARTS))

    def test_run_ends_with_an_apology(self):
        singer = Singer("Nat", "tenor")
        dates = [register.start(day, [singer]) for day in ("Mon", "Wed", "Fri")]
        register.arrive(dates[0], "Nat")
        register.excuse(dates[1], "Nat")
        register.arrive(dates[2], "Nat")
        self.assertEqual(season.longest_run(dates, "Nat"), 1)

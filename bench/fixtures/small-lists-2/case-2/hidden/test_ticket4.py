import unittest
from register import start, arrive
from roster import Singer
import season


class Ticket4(unittest.TestCase):
    def test_streak(self):
        person = Singer("Flo", "alto")
        dates = [start(d, [person]) for d in "abcd"]
        for i in [0, 1, 3]:
            arrive(dates[i], "Flo")
        dates.insert(1, start("guest", []))
        self.assertEqual(season.longest_run(dates, "Flo"), 2)
        self.assertEqual(season.longest_run(dates, "Lee"), 0)

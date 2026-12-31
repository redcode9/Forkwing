import unittest

import terrain
import cards
import routes
import journal
import pace


class TrailTests(unittest.TestCase):
    def test_handout(self):
        path = [terrain.Point("A", 0, 0, 0), terrain.Point("B", 150, 0, 20)]
        guide = routes.Guide()
        guide.add("Ridge", path)
        self.assertEqual(cards.summary(path), "150 m / +20 m / 4m")
        self.assertEqual(pace.timetable(path, "10:00"), [("A", "10:00"), ("B", "10:04")])
        walks = [journal.Walk("2026-10-10", "Ridge", 8)]
        self.assertEqual(journal.totals(guide, walks), {"metres": 150, "climb": 20, "minutes": 8})

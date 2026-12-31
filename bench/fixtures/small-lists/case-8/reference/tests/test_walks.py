import unittest

import terrain
import pace
import routes
import exchange
import journal


class TrailTests(unittest.TestCase):
    def test_csv_round_trip(self):
        points = [terrain.Point("Mill, West", 0, 10, -5), terrain.Point("Ford", 3, 14, 4)]
        self.assertEqual(exchange.read(exchange.dump(points)), points)
        self.assertEqual(terrain.length(points), 5)
        self.assertEqual(terrain.ascent(points), 9)

    def test_route_ownership(self):
        guide = routes.Guide()
        point = terrain.Point("Base", 0, 0, 0)
        guide.add("Lap", [point, point])
        guide.route("Lap").clear()
        self.assertEqual(guide.loops(), ["Lap"])

    def test_crossing_midnight(self):
        self.assertEqual(pace.arrival("23:55", 10), "00:05")

    def test_personal_best(self):
        walks = [journal.Walk("2026-03-01", "Hill", m) for m in (50, 42, 45)]
        self.assertEqual(journal.fastest(walks, "Hill"), walks[1])

    def test_vertical(self):
        a = terrain.Point("L", 0, 0, 4)
        b = terrain.Point("H", 0, 0, 14)
        self.assertEqual(terrain.distance(a, b, spatial=True), 10)

    def test_small_rise(self):
        points = [terrain.Point("A", 0, 0, 4), terrain.Point("B", 1, 0, 6)]
        self.assertEqual(terrain.ascent(points, minimum=4), 0)

    def test_plateau(self):
        points = [terrain.Point("P", 0, 0, h) for h in [0, 1, 1, 0]]
        self.assertEqual(terrain.peaks(points), [])

    def test_fast(self):
        self.assertEqual(pace.walking_minutes(300, 10, speed=100), 4)

    def test_lunch(self):
        self.assertEqual(pace.breaks(120, 60), [60])

    def test_new_name(self):
        guide = routes.Guide()
        point = terrain.Point("A", 1, 2, 3)
        guide.add("Old", [point, point])
        guide.rename("Old", "New")
        self.assertEqual(guide.names(), ["New"])

    def test_marked_header(self):
        self.assertEqual(exchange.read("\ufeffname,x,y,altitude\n"), [])

    def test_new_year(self):
        days = ["2025-12-31", "2026-01-01"]
        self.assertEqual(journal.longest_streak([journal.Walk(d, "Park", 10) for d in days]), 2)

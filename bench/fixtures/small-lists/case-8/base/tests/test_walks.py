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

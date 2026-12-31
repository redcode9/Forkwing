import unittest

import routes
import terrain


class TrailTests(unittest.TestCase):
    def test_rename(self):
        guide = routes.Guide()
        points = [terrain.Point("A", 1, 2, 3), terrain.Point("B", 2, 3, 4)]
        guide.add("South", points)
        guide.add("North", points[::-1])
        with self.assertRaises(ValueError):
            guide.rename("North", "South")
        with self.assertRaises(KeyError):
            guide.rename("West", "East")
        self.assertEqual(guide.route("South"), points)
        self.assertEqual(guide.route("North"), points[::-1])
        self.assertIsNone(guide.rename("North", "North"))
        self.assertIsNone(guide.rename("South", "East"))
        self.assertEqual(guide.route("East"), points)
        self.assertEqual(guide.names(), ["East", "North"])

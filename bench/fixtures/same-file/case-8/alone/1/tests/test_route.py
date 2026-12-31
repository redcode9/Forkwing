import unittest

import route


class RouteTests(unittest.TestCase):
    def test_reject_negative_index(self):
        stops = ["Green", "Mill"]
        with self.assertRaises(IndexError):
            route.stop_at(stops, -1)
        self.assertEqual(route.endpoints(stops), ("Green", "Mill"))

    def test_inbound_section(self):
        line = ["Museum", "Park", "Mill", "Green"]
        self.assertEqual(route.section(line, "Mill", "Museum"), ["Mill", "Park", "Museum"])

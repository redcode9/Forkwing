import unittest

import route


class RouteTests(unittest.TestCase):
    def test_index_from_end(self):
        stops = ["Green", "Mill"]
        self.assertEqual(route.stop_at(stops, -1), "Mill")
        self.assertEqual(route.endpoints(stops), ("Green", "Mill"))

    def test_inbound_section(self):
        line = ["Museum", "Park", "Mill", "Green"]
        self.assertEqual(route.section(line, "Mill", "Museum"), ["Mill", "Park", "Museum"])

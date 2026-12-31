import unittest

import stations


class StationTests(unittest.TestCase):
    def test_closed(self):
        self.assertEqual(stations.free_docks(stations.Station("Quay", 8, 6, 2)), 0)

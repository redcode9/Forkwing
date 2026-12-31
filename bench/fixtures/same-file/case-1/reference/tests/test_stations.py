import unittest

import stations


class StationTests(unittest.TestCase):
    def test_closed(self):
        self.assertEqual(stations.free_docks(stations.Station("Quay", 8, 6, 2)), 0)

    def test_exact_space(self):
        quay = stations.Station("Quay", 8, 5, 1)
        self.assertEqual(stations.return_options([quay], 2), ["Quay"])

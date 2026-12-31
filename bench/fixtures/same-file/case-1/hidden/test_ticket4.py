import unittest
import stations


class Ticket4Tests(unittest.TestCase):
    def test_blocked_docks(self):
        rows = [stations.Station("Zoo", 5, 2), stations.Station("Bay", 5, 2, 2),
                stations.Station("Arc", 5, 3)]
        self.assertEqual(stations.return_options(rows, 2), ["Arc", "Zoo"])

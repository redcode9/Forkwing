import unittest
import lockers


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        self.assertIsNone(lockers.adjacent_pair(4, [2, 4]))
        self.assertEqual(lockers.adjacent_pair(4, [2, 1]), (3, 4))

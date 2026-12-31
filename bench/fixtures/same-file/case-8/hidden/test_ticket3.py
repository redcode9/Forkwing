import unittest
import fares


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        self.assertEqual(fares.capped_day([1, 2], 500), 305)
        self.assertEqual(fares.capped_day([1, 2], 260), 260)
        with self.assertRaises(ValueError):
            fares.capped_day([], -1)

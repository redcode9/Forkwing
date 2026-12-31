import unittest
import scoring


class Ticket1(unittest.TestCase):
    def test_old_rules(self):
        self.assertEqual(scoring.points(2, 1, win=2), 2)
        self.assertEqual(scoring.points(1, 1, win=2), 1)
        self.assertEqual(scoring.points(0, 3, win=2), 0)

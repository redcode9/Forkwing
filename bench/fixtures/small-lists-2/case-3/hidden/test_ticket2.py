import unittest
from trays import Tray


class Ticket2(unittest.TestCase):
    def test_edges(self):
        tray = Tray(3, 4)
        self.assertEqual(tray.neighbors(2, 2), [(1, 2), (2, 3), (3, 2), (2, 1)])
        self.assertEqual(tray.neighbors(1, 4), [(2, 4), (1, 3)])
        with self.assertRaises(IndexError):
            tray.neighbors(4, 1)

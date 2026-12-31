import unittest
from trays import Tray
import storage


class Ticket4(unittest.TestCase):
    def test_clockwise(self):
        t = Tray(2, 3)
        t.plant(1, 3, "pea")
        t.plant(2, 2, "bean")
        out = storage.rotated(t)
        self.assertEqual((out.rows, out.columns), (3, 2))
        self.assertEqual(out.at(3, 2), "pea")
        self.assertEqual(out.at(2, 1), "bean")
        self.assertIsNone(out.at(1, 1))
        self.assertEqual(t.at(1, 3), "pea")

import unittest
from trays import Tray


class Ticket3(unittest.TestCase):
    def test_space(self):
        t = Tray(2, 3)
        t.plant(1, 2, "leek")
        self.assertEqual(list(t.gaps(2)), [(2, 1), (2, 2)])
        self.assertEqual(list(t.gaps(4)), [])
        with self.assertRaises(ValueError):
            list(t.gaps(0))

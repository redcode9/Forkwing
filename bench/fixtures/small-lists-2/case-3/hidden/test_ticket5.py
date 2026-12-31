import unittest
import inventory
from trays import Tray


class Ticket5(unittest.TestCase):
    def test_deficits(self):
        a, b = Tray(1, 2), Tray(1, 2)
        a.plant(1, 1, "pea")
        b.plant(1, 2, "pea")
        b.plant(1, 1, "bean")
        self.assertEqual(inventory.shortages([a, b], {"pea": 3, "bean": 1, "mint": 2}),
                         {"pea": 1, "mint": 2})
        self.assertEqual(inventory.shortages([b], {"pea": 0}), {})

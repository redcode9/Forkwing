import unittest

import menu
import pantry
import recipes


class KitchenTests(unittest.TestCase):
    def test_service(self):
        week = menu.Week([recipes.Recipe("Buns", 4, {"flour": 400, "salt": 8})])
        week.schedule("Sun", "buns", 2)
        stock = pantry.Pantry({"Flour": 300})
        with self.assertRaises(ValueError):
            stock.cook(week.services())
        self.assertEqual(stock.snapshot(), {"flour": 300})
        stock.add({"salt": 4})
        stock.cook(week.services())
        self.assertEqual(stock.snapshot(), {"flour": 100})

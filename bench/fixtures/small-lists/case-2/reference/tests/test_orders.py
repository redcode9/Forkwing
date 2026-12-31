import unittest

import recipes
import shopping
import cards


class KitchenTests(unittest.TestCase):
    def test_menu_rounds_before_adding(self):
        dish = recipes.Recipe("Rice", 3, {"Brown  Rice": 10})
        self.assertEqual(shopping.required([(dish, 1), (dish, 1)]), {"brown rice": 8})

    def test_order(self):
        order = {"oil": 201}
        self.assertEqual(shopping.excess(order, {"oil": 200}), {"oil": 199})
        self.assertEqual(cards.invoice(order, {"oil": 200}, {"oil": 150}), "2 x oil\nTotal 300 cents")

    def test_sizes(self):
        self.assertEqual(cards.weight(2000), "2 kg")
        self.assertEqual(cards.weight(1250), "1250 g")

    def test_scale_in_tens(self):
        self.assertEqual(recipes.scale(44, 2, 1, step=10), 30)

    def test_reserve(self):
        self.assertEqual(shopping.missing({"oil": 4}, {"oil": 4}, reserve={"oil": 1}), {"oil": 1})

    def test_chilled(self):
        self.assertEqual(shopping.split_order({"milk": 75}, {"milk"}), ({"milk": 75}, {}))

import unittest

import shopping


class KitchenTests(unittest.TestCase):
    def test_two_baskets(self):
        order = {"yogurt": 2, "rice": 5, "milk": 13, "bread": 7}
        result = shopping.split_order(order, {"ice", "milk", "yogurt"})
        self.assertEqual(result, ({"yogurt": 2, "milk": 13}, {"rice": 5, "bread": 7}))
        self.assertEqual(list(result[0]), ["yogurt", "milk"])
        self.assertEqual(list(result[1]), ["rice", "bread"])
        self.assertEqual(order, {"yogurt": 2, "rice": 5, "milk": 13, "bread": 7})
        self.assertEqual(shopping.split_order({}, set()), ({}, {}))

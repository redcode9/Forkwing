import unittest

import shopping


class KitchenTests(unittest.TestCase):
    def test_keep_back(self):
        need = {"a": 4, "b": 10, "c": 2}
        stock = {"a": 6, "b": 2, "c": 2}
        reserve = {"a": 3, "b": 20, "d": 1}
        self.assertEqual(shopping.missing(need, stock, reserve=reserve), {"a": 1, "b": 10})
        self.assertEqual(shopping.missing(need, stock, reserve=None), {"b": 8})
        self.assertEqual(stock, {"a": 6, "b": 2, "c": 2})
        self.assertEqual(need, {"a": 4, "b": 10, "c": 2})
        self.assertEqual(reserve, {"a": 3, "b": 20, "d": 1})

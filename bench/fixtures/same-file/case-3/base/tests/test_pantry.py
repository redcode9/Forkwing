import unittest

import pantry


class PantryTests(unittest.TestCase):
    def test_shortfall(self):
        self.assertEqual(pantry.shopping_list({"oats": 2}, {"oats": 1}), ["oats"])

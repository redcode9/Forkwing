import unittest
import pantry


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        stock = {"soup": 2, "pasta": 4, "tea": 1}
        self.assertEqual(pantry.surplus(stock, {"soup": 2, "tea": 3}), {"pasta": 4})
        self.assertEqual(stock["pasta"], 4)

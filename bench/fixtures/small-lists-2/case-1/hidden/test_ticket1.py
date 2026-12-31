import unittest
from charges import print_cost


class Ticket1(unittest.TestCase):
    def test_voucher(self):
        self.assertEqual(print_cost(7, free=2), 150)
        self.assertEqual(print_cost(1, free=3), 0)
        with self.assertRaises(ValueError):
            print_cost(2, free=-1)

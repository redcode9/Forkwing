import unittest
import payments


class Ticket3Tests(unittest.TestCase):
    def test_small_charge(self):
        self.assertEqual(payments.split_charge(2, 4), [1, 1, 0, 0])
        with self.assertRaises(ValueError):
            payments.split_charge(2, 0)

import unittest

import payments


class PaymentTests(unittest.TestCase):
    def test_surplus(self):
        self.assertEqual(payments.settlement(220, 300), {"due": 0, "refund": 80})

    def test_uneven_split(self):
        self.assertEqual(payments.split_charge(10, 3), [4, 3, 3])

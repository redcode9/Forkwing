import unittest

import payments


class PaymentTests(unittest.TestCase):
    def test_surplus(self):
        self.assertEqual(payments.settlement(220, 300), {"due": 0, "refund": 80})

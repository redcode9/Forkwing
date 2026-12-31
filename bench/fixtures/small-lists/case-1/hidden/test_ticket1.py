import unittest

import rates


class WorkshopTests(unittest.TestCase):
    def test_promotion(self):
        self.assertEqual(rates.fare("city", 31, cap=320), 320)
        self.assertEqual(rates.fare("city", 31, cap=600), 400)
        self.assertEqual(rates.fare("cargo", 1, cap=0), 0)
        self.assertEqual(rates.fare("city", 31, cap=None), 400)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            rates.fare("city", 1, cap=-1)
        with self.assertRaises(ValueError):
            rates.fare("city", 0, cap=0)

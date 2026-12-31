import unittest

import oven


class OvenTests(unittest.TestCase):
    def test_fahrenheit_conversion(self):
        self.assertEqual(oven.fahrenheit(180), 356)

    def test_fan_rounding(self):
        self.assertEqual(oven.fan_setting(183), 165)

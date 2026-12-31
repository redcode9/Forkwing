import unittest
import units


class Ticket2(unittest.TestCase):
    def test_convert(self):
        self.assertAlmostEqual(float(units.from_fahrenheit(33)), 5 / 9)
        self.assertAlmostEqual(float(units.from_fahrenheit(-40)), -40)

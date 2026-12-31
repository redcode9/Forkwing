import unittest
import units


class Ticket1(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(units.temperature(-5, scale="F"), "23.0°F")
        self.assertEqual(units.temperature(16, scale="C"), "16.0°C")
        with self.assertRaises(ValueError):
            units.temperature(3, scale="K")

import unittest
import climate
from observations import Reading


class Ticket3(unittest.TestCase):
    def test_trace(self):
        log = [Reading(f"2026-03-0{i}", 5, rain, 4) for i, rain in enumerate([0.1, 1, 1.1], 1)]
        self.assertEqual(climate.wet_days(log, threshold=1), 1)
        with self.assertRaises(ValueError):
            climate.wet_days([], threshold=-1)

import unittest
import stays
from datetime import date


class Ticket2Tests(unittest.TestCase):
    def test_selected_nights(self):
        start, end = date(2026, 6, 12), date(2026, 6, 16)
        peak = {date(2026, 6, 11), start, date(2026, 6, 14)}
        self.assertEqual(stays.peak_charge(start, end, peak, 950), 1900)
        with self.assertRaises(ValueError):
            stays.peak_charge(end, start, peak, 950)

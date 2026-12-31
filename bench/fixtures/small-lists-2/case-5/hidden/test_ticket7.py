import unittest
import climate
from observations import Reading


class Ticket7(unittest.TestCase):
    def test_month_totals(self):
        log = [Reading("2025-06-01", 1, 0.15, 2), Reading("2024-06-02", 2, 0, 1),
               Reading("2025-06-09", 3, 0.2, 2)]
        totals = climate.rain_by_month(log)
        self.assertEqual(set(totals), {"2024-06", "2025-06"})
        self.assertAlmostEqual(float(totals["2025-06"]), 0.35)
        self.assertAlmostEqual(float(totals["2024-06"]), 0)

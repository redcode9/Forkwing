import unittest
import bulletin
from observations import Reading


class Ticket6(unittest.TestCase):
    def test_alerts(self):
        log = [Reading("2026-05-04", -1, 1, 63), Reading("2026-05-01", 0, 0, 59),
               Reading("2026-05-02", 5, 0, 60)]
        self.assertEqual(bulletin.alert_days(log),
                         [("2026-05-02", ["high wind"]), ("2026-05-04", ["frost", "high wind"])])

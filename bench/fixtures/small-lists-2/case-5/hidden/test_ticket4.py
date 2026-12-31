import unittest
import climate
from observations import Reading


class Ticket4(unittest.TestCase):
    def test_calendar(self):
        log = [Reading("2024-" + day, 2, rain, 1) for day, rain in
               [("03-01", 0), ("02-27", 0), ("03-03", 0), ("02-29", 0), ("03-02", 1)]]
        self.assertEqual(climate.dry_spell(log), 2)
        self.assertEqual(climate.dry_spell([]), 0)

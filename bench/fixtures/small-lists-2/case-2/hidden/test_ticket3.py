import unittest
import reports
from register import start, arrive
from roster import Singer


class Ticket3(unittest.TestCase):
    def test_voices(self):
        s = start("Thu", [Singer("T", "tenor"), Singer("B", "bass")])
        arrive(s, "T")
        self.assertEqual(reports.short_parts(s, 1), ["soprano", "alto", "bass"])
        self.assertEqual(reports.short_parts(s, 0), [])

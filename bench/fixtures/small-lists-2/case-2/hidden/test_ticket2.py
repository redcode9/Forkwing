import unittest
import reports
from register import start, excuse
from roster import Singer


class Ticket2(unittest.TestCase):
    def test_list(self):
        s = start("May", [Singer(n, "alto") for n in ["Zoe", "Jin", "Ali"]])
        self.assertEqual(reports.apologies(s), "")
        excuse(s, "Zoe")
        excuse(s, "Ali")
        self.assertEqual(reports.apologies(s), "Ali, Zoe")

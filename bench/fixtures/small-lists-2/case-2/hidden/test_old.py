import unittest
from register import start, arrive, excuse, roll_call
from reports import sign_in, missing
from roster import Singer
from seating import seat_labels


class ExistingWorkflow(unittest.TestCase):
    def test_door_list(self):
        s = start("Tue", [Singer(n, "alto") for n in ["Zoe", "Ivy", "Bea"]])
        self.assertEqual(sign_in(s), ["[ ] Bea", "[ ] Ivy", "[ ] Zoe"])
        excuse(s, "Ivy")
        self.assertEqual(missing(s), ["Bea", "Zoe"])
        arrive(s, "Zoe")
        arrive(s, "Bea")
        self.assertEqual(roll_call(s)[0], ("Bea", "present"))
        self.assertEqual(seat_labels(s, 2)[0][-1], "Zoe")

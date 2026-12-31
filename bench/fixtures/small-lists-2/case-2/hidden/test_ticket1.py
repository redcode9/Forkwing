import unittest
from roster import Singer, names


class Ticket1(unittest.TestCase):
    def test_voices(self):
        people = [Singer("Z", "alto"), Singer("B", "bass"), Singer("A", "alto")]
        self.assertEqual(names(people, part="alto"), ["A", "Z"])
        self.assertEqual(names(people, part="tenor"), [])
        self.assertEqual(names(people, part=None), ["A", "B", "Z"])

import unittest
import form
from fixtures import Match


class Ticket4(unittest.TestCase):
    def test_run(self):
        s = [Match(4, "A", "C", 1, 1), Match(1, "A", "B", 2, 1),
             Match(2, "B", "A", 1, 0), Match(3, "B", "A", 0, 3)]
        self.assertEqual(form.unbeaten(s, "A"), 2)
        self.assertEqual(form.unbeaten(s, "B"), 0)
        self.assertEqual(form.unbeaten(s, "D"), 0)

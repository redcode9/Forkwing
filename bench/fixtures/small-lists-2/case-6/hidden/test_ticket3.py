import unittest
import form
from fixtures import Match


class Ticket3(unittest.TestCase):
    def test_recent(self):
        s = [Match(3, "B", "A", 2, 0), Match(1, "A", "B", 1, 0), Match(2, "A", "C", 1, 1)]
        self.assertEqual(form.form_string(s, "A", last=2), "DL")
        self.assertEqual(form.form_string(s, "A", last=0), "")
        self.assertEqual(form.form_string(s, "A", last=None), "WDL")
        with self.assertRaises(ValueError):
            form.form_string(s, "A", last=-1)

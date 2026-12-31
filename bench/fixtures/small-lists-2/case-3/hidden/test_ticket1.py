import unittest
from labels import code


class Ticket1(unittest.TestCase):
    def test_size(self):
        self.assertEqual(code("radish", width=4), "RADI")
        self.assertEqual(code("pea", width=5), "PEA")
        self.assertEqual(code(None, width=1), ".")
        with self.assertRaises(ValueError):
            code("pea", width=0)

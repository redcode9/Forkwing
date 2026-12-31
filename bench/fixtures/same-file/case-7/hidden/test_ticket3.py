import unittest
import rota


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        names = ["Mina", "Bea", "Cai"]
        self.assertEqual(rota.rotate(names, 7), ["Bea", "Cai", "Mina"])
        self.assertEqual(names, ["Mina", "Bea", "Cai"])
        self.assertIsNot(rota.rotate(names, 0), names)

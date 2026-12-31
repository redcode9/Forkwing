import unittest

import rota


class RotaTests(unittest.TestCase):
    def test_next_resident(self):
        self.assertEqual(rota.next_week(["Lena", "Lee"]), ["Lee", "Lena"])

    def test_wrap_around(self):
        self.assertEqual(rota.rotate(["Lena", "Lee", "Al"], 5), ["Al", "Lena", "Lee"])
        self.assertEqual(rota.rotate([], 3), [])

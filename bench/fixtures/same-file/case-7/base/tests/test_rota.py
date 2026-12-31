import unittest

import rota


class RotaTests(unittest.TestCase):
    def test_next_resident(self):
        self.assertEqual(rota.next_week(["Lena", "Lee"]), ["Lee", "Lena"])

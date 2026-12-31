import unittest

import exchange
import terrain


class TrailTests(unittest.TestCase):
    def test_spreadsheet(self):
        text = "\ufeffname,x,y,altitude\r\nMill,1,-2,10\r\nA\ufeffB,2,3,4\r\n"
        self.assertEqual(exchange.read(text), [
            terrain.Point("Mill", 1, -2, 10), terrain.Point("A\ufeffB", 2, 3, 4)])
        with self.assertRaises(ValueError):
            exchange.read("\ufeffname,x,y,height\n")

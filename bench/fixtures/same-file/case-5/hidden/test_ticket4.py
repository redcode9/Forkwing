import unittest
import extras


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        stock = {"vest": 5}
        self.assertEqual(extras.return_items(["vest", "vest", "oar"], stock), 3)
        self.assertEqual(stock, {"vest": 7, "oar": 1})

import unittest
import route


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        line = ["Orchard", "Lane", "Pond"]
        for index in (-1, -3, 3):
            with self.assertRaises(IndexError):
                route.stop_at(line, index)
        self.assertEqual(route.stop_at(line, 2), "Pond")

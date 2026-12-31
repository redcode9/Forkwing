import unittest
import route
import signs


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        line = ["Main Street", "River", "West End"]
        self.assertEqual(route.destination(line, True), "Main Street")
        self.assertEqual(signs.headsign(line, True), "TO MAIN STREET")
        with self.assertRaises(IndexError):
            route.destination([], True)

import unittest
import catalog


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        with self.assertRaises(KeyError):
            catalog.lookup({"R17": catalog.Book("Atlas", "Travel", True)}, "R18")

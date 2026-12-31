import unittest
import catalog


class TogetherTests(unittest.TestCase):
    def test_request(self):
        copies = {"H": catalog.Book("Hills", "Walks", True)}
        self.assertEqual(catalog.pull_list(copies, ["OLD", "H"]), ["Hills"])

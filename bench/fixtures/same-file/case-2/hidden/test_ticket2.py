import unittest
import catalog


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        copies = {"K": catalog.Book("Kites", "N", True), "A": catalog.Book("Atlas", "T", True),
                  "R": catalog.Book("Rivers", "T", False)}
        self.assertEqual(catalog.pull_list(copies, ["K", "R", "A", "K"]), ["Kites", "Atlas", "Kites"])

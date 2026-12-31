import unittest

import catalog


class SlipTests(unittest.TestCase):
    def test_available(self):
        copies = {"A": catalog.Book("Stone", "F"), "B": catalog.Book("Dunes", "F", False)}
        self.assertEqual(catalog.pull_list(copies, ["B", "A", "A"]), ["Stone", "Stone"])

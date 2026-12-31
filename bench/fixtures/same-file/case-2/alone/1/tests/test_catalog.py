import unittest

import catalog


class CatalogTests(unittest.TestCase):
    def test_unregistered_barcode(self):
        with self.assertRaises(KeyError):
            catalog.lookup({}, "B74")
        self.assertEqual(catalog.scan_title({}, "B74"), "Unknown copy")

    def test_scan_known_copy(self):
        copy = catalog.Book("Mountain trails", "Travel")
        copies = catalog.index([("G38", copy)])
        self.assertIs(catalog.lookup(copies, "G38"), copy)
        self.assertEqual(catalog.scan_title(copies, "G38"), "Mountain trails")

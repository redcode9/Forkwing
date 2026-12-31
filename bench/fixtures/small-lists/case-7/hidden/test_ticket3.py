import unittest

import catalog


class LibraryTests(unittest.TestCase):
    def test_paste(self):
        a = catalog.Copy("A", "Snow   Day", "Jay")
        b = catalog.Copy("B", "May", "Snow Day")
        c = catalog.Copy("C", "A snow day", "Yu")
        self.assertEqual(catalog.search([c, a, b], "  NOW\t  Da "), [c, a])
        self.assertEqual(catalog.search([a, b], "   "), [a, b])

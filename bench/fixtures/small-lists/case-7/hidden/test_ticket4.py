import unittest

import catalog


class LibraryTests(unittest.TestCase):
    def test_articles(self):
        for title, key in [(" The  Bell ", "bell"), ("AN Apple", "apple"), ("A The Cat", "the cat"),
                           ("The", "the"), ("Theatre", "theatre"), (" Straße ", "strasse")]:
            self.assertEqual(catalog.sort_title(title), key)

import unittest

import holds


class LibraryTests(unittest.TestCase):
    def test_one_step(self):
        queue = holds.Holds()
        for name in ["Ed", "Mo", "Lee", "Tess"]:
            queue.request("A", name)
        self.assertIs(queue.defer("A", "Mo"), True)
        self.assertIs(queue.defer("A", "Tess"), False)
        self.assertIs(queue.defer("A", "Pat"), False)
        self.assertIs(queue.defer("B", "Ed"), False)
        self.assertEqual(queue.waiting("A"), ["Ed", "Lee", "Mo", "Tess"])

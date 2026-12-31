import unittest

import holds


class LibraryTests(unittest.TestCase):
    def test_leave(self):
        queue = holds.Holds()
        for code, name in [("Z", "I"), ("A", "J"), ("A", "I"), ("A", "K"), ("B", "J")]:
            queue.request(code, name)
        self.assertEqual(queue.cancel_all("I"), ["A", "Z"])
        self.assertEqual(queue.waiting("A"), ["J", "K"])
        self.assertEqual(queue.waiting("Z"), [])
        self.assertEqual(queue.waiting("B"), ["J"])
        self.assertEqual(queue.cancel_all("I"), [])

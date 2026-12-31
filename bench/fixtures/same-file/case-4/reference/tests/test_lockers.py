import unittest

import lockers


class LockersTests(unittest.TestCase):
    def test_first_vacancy(self):
        self.assertEqual(lockers.allocate(4, [1, 3]), 2)

    def test_skip_isolated_vacancy(self):
        self.assertEqual(lockers.adjacent_pair(5, [2]), (3, 4))

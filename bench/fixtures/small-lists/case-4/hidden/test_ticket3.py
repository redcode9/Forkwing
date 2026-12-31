import unittest

import rooms


class CalendarTests(unittest.TestCase):
    def test_presentations(self):
        a = rooms.Room("A", 4, 1, True)
        b = rooms.Room("B", 4, 0, True)
        c = rooms.Room("C", 3, 0)
        d = rooms.Room("D", 2, 1, True)
        items = [b, d, c, a]
        self.assertEqual(rooms.suitable(items, 3, screen=True), [a, b])
        self.assertEqual(rooms.suitable(items, 3, screen=False), [c, a, b])

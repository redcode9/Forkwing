import unittest

import hours


class CalendarTests(unittest.TestCase):
    def test_usable(self):
        busy = [(70, 90), (25, 50), (20, 35), (52, 60)]
        self.assertEqual(hours.gaps(0, 100, busy, minimum=10), [(0, 20), (60, 70), (90, 100)])
        self.assertEqual(hours.gaps(0, 5, [], minimum=6), [])
        with self.assertRaises(ValueError):
            hours.gaps(0, 10, [], minimum=0)

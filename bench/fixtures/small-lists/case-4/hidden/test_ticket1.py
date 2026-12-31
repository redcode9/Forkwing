import unittest

import hours


class CalendarTests(unittest.TestCase):
    def test_clock_face(self):
        for minute, label in [(0, "12:00 AM"), (1440, "12:00 AM"), (720, "12:00 PM"), (785, "1:05 PM")]:
            self.assertEqual(hours.clock(minute, twelve=True), label)
        with self.assertRaises(ValueError):
            hours.clock(1441, twelve=True)

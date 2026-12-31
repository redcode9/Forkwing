import unittest

import hours
import rooms
import bookings


class CalendarTests(unittest.TestCase):
    def test_midnight(self):
        self.assertEqual(hours.parse("24:00"), 1440)
        self.assertEqual(hours.clock(1440), "24:00")
        with self.assertRaises(ValueError):
            hours.parse("24:01")

    def test_conflict(self):
        day = bookings.Day([rooms.Room("A", 4, 1)])
        day.add(bookings.Meeting("A", "Show", 90, 130))
        day.add(bookings.Meeting("A", "Tell", 130, 160))
        with self.assertRaises(ValueError):
            day.add(bookings.Meeting("A", "Standup", 120, 140))
        self.assertEqual(day.openings("A", 100, 170), [(160, 170)])

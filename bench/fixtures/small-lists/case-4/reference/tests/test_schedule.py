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

    def test_morning(self):
        self.assertEqual(hours.clock(61, twelve=True), "1:01 AM")

    def test_quick_break(self):
        self.assertEqual(hours.gaps(0, 60, [(5, 40)], minimum=15), [(40, 60)])

    def test_no_screen(self):
        self.assertEqual(rooms.suitable([rooms.Room("A", 5, 1)], 3, screen=True), [])

    def test_move_later(self):
        day = bookings.Day([rooms.Room("A", 5, 1)])
        event = bookings.Meeting("A", "Tea", 10, 20)
        day.add(event)
        self.assertEqual(day.move(event, 30, 40).start, 30)

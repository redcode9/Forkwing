import unittest

import bookings
import rooms


class CalendarTests(unittest.TestCase):
    def test_reschedule(self):
        day = bookings.Day([rooms.Room("A", 5, 0)])
        first = bookings.Meeting("A", "Demo", 10, 30)
        last = bookings.Meeting("A", "Quiz", 40, 60)
        day.add(first)
        day.add(last)
        for start, end in [(25, 45), (20, 20)]:
            with self.assertRaises(ValueError):
                day.move(first, start, end)
            self.assertEqual(day.agenda("A"), [first, last])
        moved = bookings.Meeting("A", "Demo", 20, 40)
        booked = day.move(first, 20, 40)
        self.assertEqual(booked, moved)
        self.assertEqual(day.agenda("A"), [moved, last])
        later = bookings.Meeting("A", "Demo", 60, 75)
        self.assertEqual(day.move(booked, 60, 75), later)
        self.assertEqual(day.agenda("A"), [last, later])

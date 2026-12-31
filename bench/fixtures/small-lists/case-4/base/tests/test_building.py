import unittest

import bookings
import reports
import rooms


class CalendarTests(unittest.TestCase):
    def test_quiet(self):
        day = bookings.Day([rooms.Room("A", 2, 0), rooms.Room("B", 3, 0)])
        day.add(bookings.Meeting("B", "Tea", 50, 80))
        day.add(bookings.Meeting("A", "Call", 20, 70))
        self.assertEqual(reports.building_breaks(day, 0, 100), [(0, 20), (80, 100)])
        self.assertEqual(reports.booked(day, "A"), 50)

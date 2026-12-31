import unittest

import bookings
import rooms
import signs


class CalendarTests(unittest.TestCase):
    def test_desk(self):
        day = bookings.Day([rooms.Room("A", 4, 0), rooms.Room("B", 6, 1, True)])
        day.add(bookings.Meeting("A", "Tea", 540, 545))
        self.assertEqual(signs.status(day, "A", 540), "Busy until 09:05")
        self.assertEqual(day.suggest(3, 545, 550), "A")
        self.assertEqual(signs.free_times(day, "A", 539, 550), ["08:59–09:00", "09:05–09:10"])

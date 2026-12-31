import unittest
import clock


class Ticket2(unittest.TestCase):
    def test_offset(self):
        self.assertEqual(clock.shift("10:03", -5), "09:58")
        self.assertEqual(clock.shift("00:59", 1), "01:00")
        for time, delta in [("00:00", -1), ("23:58", 2)]:
            with self.assertRaises(ValueError):
                clock.shift(time, delta)

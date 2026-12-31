import unittest
import clock


class Ticket1(unittest.TestCase):
    def test_round_up(self):
        self.assertEqual(clock.span("10:03", "10:19", step=15), 30)
        self.assertEqual(clock.span("10:03", "10:18", step=15), 15)
        with self.assertRaises(ValueError):
            clock.span("10:00", "10:10", step=0)

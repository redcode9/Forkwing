import unittest
import oven


class Ticket3Tests(unittest.TestCase):
    def test_request(self):
        self.assertEqual(oven.fan_setting(207), 185)
        self.assertEqual(oven.fan_setting(208), 190)

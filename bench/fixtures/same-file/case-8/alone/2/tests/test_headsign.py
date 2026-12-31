import unittest

import signs


class HeadsignTests(unittest.TestCase):
    def test_headsign(self):
        line = ["School", "Port", "Station"]
        self.assertEqual(signs.headsign(line, True), "TO SCHOOL")
        self.assertEqual(signs.headsign(line, False), "TO STATION")

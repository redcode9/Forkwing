import unittest
import signs


class TogetherTests(unittest.TestCase):
    def test_request(self):
        self.assertEqual(signs.headsign(["Park", "Town Hall"], False), "TO TOWN HALL")

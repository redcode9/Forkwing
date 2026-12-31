import unittest
import cards


class TogetherTests(unittest.TestCase):
    def test_request(self):
        self.assertEqual(cards.resize({"flour": "225", "yeast": "3.5"}, 0.5),
                         {"flour": 112.5, "yeast": 1.75})

import unittest

import manifest


class ShippingTests(unittest.TestCase):
    def test_raw_codes(self):
        self.assertEqual(manifest.repeats(["a", "A", "a", " a", "B", "a", "B"]), {"a": 3, "B": 2})
        self.assertEqual(manifest.repeats([]), {})

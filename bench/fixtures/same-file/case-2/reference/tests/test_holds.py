import unittest

import holds


class HoldsTests(unittest.TestCase):
    def test_reservation_blocks_other_readers(self):
        self.assertFalse(holds.can_borrow(["Ellen"], "Max"))

    def test_place_in_line(self):
        self.assertEqual(holds.position(["Ellen", "Max"], "Max"), 2)
        self.assertIsNone(holds.position([], "Max"))

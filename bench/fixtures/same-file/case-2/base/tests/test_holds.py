import unittest

import holds


class HoldsTests(unittest.TestCase):
    def test_reservation_blocks_other_readers(self):
        self.assertFalse(holds.can_borrow(["Ellen"], "Max"))

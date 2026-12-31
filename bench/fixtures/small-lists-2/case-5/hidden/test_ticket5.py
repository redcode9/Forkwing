import unittest
import observations
from observations import Reading


class Ticket5(unittest.TestCase):
    def test_bounds(self):
        a, b, c = [Reading(f"2025-03-0{i}", 1, 2, 3) for i in [1, 2, 3]]
        items = observations.between([c, a, b], "2025-03-02", "2025-03-03")
        self.assertEqual(len(items), 2)
        self.assertIs(items[0], b)
        self.assertIs(items[1], c)
        self.assertEqual(observations.between([a], "2025-03-02", "2025-03-01"), [])

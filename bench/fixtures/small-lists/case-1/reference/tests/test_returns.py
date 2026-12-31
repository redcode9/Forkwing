import unittest

import desk
import fleet
import closing


class WorkshopTests(unittest.TestCase):
    def test_return_to_another_rack(self):
        shop = desk.Desk([fleet.Bike("A", "cargo", "Pier")])
        self.assertEqual(shop.checkout("A", "Lee", 120), 5000)
        self.assertEqual(shop.rack("Pier"), [])
        with self.assertRaises(ValueError):
            shop.checkin("A", "Gate", 119)
        self.assertEqual(shop.outstanding(), ["A"])
        shop.checkin("A", "Gate", 180)
        self.assertEqual(shop.rack("Gate"), ["A"])
        self.assertEqual(closing.till(shop), "A $8.50\nDay total $8.50")

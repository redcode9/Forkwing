import unittest

import closing
import desk
import fleet
import slips


class WorkshopTests(unittest.TestCase):
    def test_ordinary_day(self):
        shop = desk.Desk([fleet.Bike("Z", "city", "Mill"), fleet.Bike("A", "cargo", "Mill")])
        self.assertEqual(shop.rack("Mill"), ["A", "Z"])
        self.assertEqual(slips.estimate("city", 31), "city / 31 min / $4.00")
        shop.checkout("Z", "Kim", 90)
        ride = shop.checkin("Z", "Mill", 121)
        self.assertEqual(closing.earnings([ride]), {"city": 400})
        self.assertTrue(slips.receipt(ride).endswith("Total $4.00"))

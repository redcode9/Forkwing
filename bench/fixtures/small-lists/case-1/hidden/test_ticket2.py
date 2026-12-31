import unittest

import fleet


class WorkshopTests(unittest.TestCase):
    def test_by_type(self):
        bikes = [fleet.Bike("Z", "city", "W"), fleet.Bike("A", "city", "W"),
                 fleet.Bike("C", "cargo", "W"), fleet.Bike("B", "city", "S"),
                 fleet.Bike("D", "city", "W", False)]
        self.assertEqual(fleet.available(bikes, "W", kind="city"), ["A", "Z"])
        self.assertEqual(fleet.available(bikes, "W", kind=None), ["A", "C", "Z"])
        self.assertEqual(fleet.available(bikes, "W", kind="City"), [])

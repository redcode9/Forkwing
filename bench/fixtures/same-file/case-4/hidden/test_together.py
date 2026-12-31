import unittest
import parcels
from datetime import date


class TogetherTests(unittest.TestCase):
    def test_request(self):
        parcel = parcels.Parcel("LT20", 8, date(2026, 9, 1))
        self.assertEqual(parcels.pickup_notice(parcel), "LT20: open locker 8")

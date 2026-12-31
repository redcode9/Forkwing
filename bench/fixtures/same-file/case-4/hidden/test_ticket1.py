import unittest
import parcels
from datetime import date


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        for number in (None, 42):
            parcel = parcels.Parcel("BG90", number, date(2025, 6, 30))
            self.assertEqual(parcels.details(parcel), {"tracking": "BG90", "locker": number})

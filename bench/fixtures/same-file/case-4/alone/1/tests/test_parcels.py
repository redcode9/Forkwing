import unittest
from datetime import date

import parcels


class ParcelsTests(unittest.TestCase):
    def test_collection_fields(self):
        parcel = parcels.Parcel("NB2", 6, date.today())
        self.assertEqual(parcels.details(parcel), {"tracking": "NB2", "locker": 6})
        self.assertEqual(parcels.location(parcel), "Locker 6")

    def test_counter_dropoff(self):
        parcel = parcels.Parcel("RT32", None, date(2026, 7, 18))
        self.assertEqual(parcels.by_location([parcel]), {"Front desk": ["RT32"]})

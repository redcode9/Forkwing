import unittest
from datetime import date

import parcels


class NoticeTests(unittest.TestCase):
    def test_notice(self):
        parcel = parcels.Parcel("BN6", 12, date.today())
        self.assertEqual(parcels.pickup_notice(parcel), "BN6: open locker 12")

import unittest
import parcels
from datetime import date


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        parcel = parcels.Parcel("AD21", None, date(2025, 6, 30))
        self.assertEqual(parcels.pickup_notice(parcel), "AD21: collect at counter")

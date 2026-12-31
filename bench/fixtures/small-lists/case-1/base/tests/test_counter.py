import unittest

import rates
import fleet
import slips


class WorkshopTests(unittest.TestCase):
    def test_started_blocks(self):
        self.assertEqual(rates.fare("city", 30), 250)
        self.assertEqual(rates.fare("city", 31), 400)
        with self.assertRaises(ValueError):
            rates.fare("junior", 0)

    def test_signs(self):
        self.assertEqual(rates.money(-5), "-$0.05")

    def test_ticket_window(self):
        self.assertEqual(slips.deposit_note("city"), "Refundable hold $20.00")

    def test_duplicate_tag(self):
        bike = fleet.Bike("B", "city", "Mill")
        with self.assertRaises(ValueError):
            fleet.register([bike, bike])

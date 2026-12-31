import unittest
import inventory
import labels
import sowing
import storage
from trays import Tray


class WorkflowTests(unittest.TestCase):
    def test_fill_and_lift(self):
        tray = Tray(2, 2)
        tray.plant(1, 2, "sage")
        self.assertEqual(sowing.fill(tray, "kale", 2), [(1, 1), (2, 1)])
        self.assertEqual(labels.diagram(tray), "KAL SAG\nKAL .")
        self.assertEqual(tray.lift(1, 1), "kale")
        self.assertEqual(inventory.available([tray]), 2)

    def test_overflow(self):
        tray = Tray(1, 1)
        with self.assertRaises(ValueError):
            sowing.fill(tray, "pea", 2)
        self.assertIsNone(tray.at(1, 1))
        with self.assertRaises(IndexError):
            tray.plant(0, 1, "pea")

    def test_csv(self):
        tray = Tray(2, 1)
        tray.plant(2, 1, "Kale, red")
        other = storage.duplicate(tray)
        self.assertEqual(other.lift(2, 1), "Kale, red")
        self.assertEqual(tray.at(2, 1), "Kale, red")

    def test_harvest(self):
        tray = Tray(1, 3)
        sowing.fill(tray, "chard", 2)
        self.assertEqual(inventory.stock([tray]), {"chard": 2})
        self.assertEqual(sowing.harvest(tray, "chard"), [(1, 1), (1, 2)])

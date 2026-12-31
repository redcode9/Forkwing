import unittest
from trays import Tray
from labels import labels, diagram
from inventory import pick_list
from storage import dump, load


class ExistingWorkflow(unittest.TestCase):
    def test_printed_plan(self):
        tray = Tray(1, 3)
        tray.plant(1, 3, "dill")
        tray.plant(1, 1, "carrot")
        saved = load(dump(tray))
        self.assertEqual(labels(saved), ["R1C1 CAR", "R1C3 DIL"])
        self.assertEqual(diagram(saved), "CAR . DIL")
        self.assertEqual(pick_list([saved]), ["CAR x 1", "DIL x 1"])

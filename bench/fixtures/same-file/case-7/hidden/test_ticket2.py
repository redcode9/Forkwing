import unittest
import chores


class Ticket2Tests(unittest.TestCase):
    def test_request(self):
        tasks = [chores.Task("Shop", "Kitchen", 25, 4), chores.Task("Fold", "Den", 8, 3),
                 chores.Task("Sweep", "Hall", 6, 3), chores.Task("Bins", "Porch", 2, 1)]
        self.assertEqual(chores.quick_plan(tasks, 10), ["Fold", "Bins"])
        self.assertEqual(chores.quick_plan(tasks, 0), [])

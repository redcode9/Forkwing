import unittest

import chores


class PlanningTests(unittest.TestCase):
    def test_planning(self):
        tasks = [chores.Task("Mop", "Hall", 15, 2), chores.Task("Sweep", "Deck", 5, 1)]
        self.assertEqual(chores.quick_plan(tasks, 10), ["Sweep"])
        self.assertEqual(chores.quick_plan(tasks, 20), ["Mop", "Sweep"])

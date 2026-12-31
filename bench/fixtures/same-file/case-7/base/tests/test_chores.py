import unittest

import chores


class ChoresTests(unittest.TestCase):
    def test_sort_in_place(self):
        low = chores.Task("Dust", "Den", 5, 1)
        high = chores.Task("Dishes", "Kitchen", 10, 4)
        tasks = [low, high]
        chores.arrange(tasks)
        self.assertEqual(tasks, [high, low])

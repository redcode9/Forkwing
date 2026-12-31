import unittest

import chores


class ChoresTests(unittest.TestCase):
    def test_sort_without_mutating(self):
        low = chores.Task("Dust", "Den", 5, 1)
        high = chores.Task("Dishes", "Kitchen", 10, 4)
        tasks = [low, high]
        self.assertEqual(chores.arrange(tasks), [high, low])
        self.assertEqual(tasks, [low, high])
        self.assertEqual(chores.first_task(tasks), high)

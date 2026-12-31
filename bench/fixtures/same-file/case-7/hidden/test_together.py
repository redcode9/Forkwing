import unittest
import chores


class TogetherTests(unittest.TestCase):
    def test_request(self):
        tasks = [chores.Task("Water plants", "Hall", 10, 1), chores.Task("Feed cat", "Kitchen", 6, 9)]
        before = tasks.copy()
        self.assertEqual(chores.quick_plan(tasks, 10), ["Feed cat"])
        self.assertEqual(tasks, before)

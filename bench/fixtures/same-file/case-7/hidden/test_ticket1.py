import unittest
import chores


class Ticket1Tests(unittest.TestCase):
    def test_request(self):
        a = chores.Task("Iron", "Den", 15, 2)
        b = chores.Task("Bins", "Hall", 4, 5)
        c = chores.Task("Wash", "Bath", 8, 5)
        tasks = [a, b, c]
        self.assertEqual(chores.arrange(tasks), [b, c, a])
        self.assertEqual(tasks, [a, b, c])
        self.assertIsNot(chores.arrange(tasks), tasks)

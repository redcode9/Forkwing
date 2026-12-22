import unittest

from bench.backlog_check import REQUEST, bundles, ticket
from bench.real_bugs import PROMPT


class BacklogCheckTests(unittest.TestCase):
    def test_each_task_appears_once_and_seeds_differ(self):
        tasks = {f't{i}': {} for i in range(20)}
        first = bundles(tasks, 10, 1)
        self.assertEqual([len(b) for b in first], [10, 10])
        self.assertEqual(sorted(sum(first, [])), sorted(tasks))
        self.assertEqual(first, bundles(tasks, 10, 1))
        self.assertNotEqual(first, bundles(tasks, 10, 2))

    def test_a_ticket_keeps_the_task_and_names_its_folder(self):
        text = ticket(3, dict(prompt=PROMPT.replace('issue', 'task').strip() + '\n\nTitle\n\nBody'))
        self.assertEqual(text, '# Ticket 03\n\nProject folder: `project-03`\n\nTitle\n\nBody\n')

    def test_the_request_names_no_workflow(self):
        for word in ('agent', 'parallel', 'orkwing', 'uperpowers'):
            self.assertNotIn(word, REQUEST)


if __name__ == '__main__':
    unittest.main()

import unittest
from pathlib import Path

from bench.hermes_workers import actor, calls, results


class HermesWorkers(unittest.TestCase):
    def test_requests_are_told_apart_by_the_first_user_message(self):
        def request(text):
            return dict(messages=[dict(role='system', content='WORKER-a'), dict(role='user', content=text),
                                  dict(role='user', content='WORKER-b')])
        self.assertEqual(actor(request('context, then WORKER-b: do it')), 'b')
        self.assertEqual(actor(request('Do the tickets')), 'lead')

    def test_every_worker_has_one_task_and_one_command(self):
        found = calls(Path('/p'), 'abc')
        self.assertEqual(len(found['lead'][0][1]['tasks']), 3)
        self.assertEqual(set(found), {'lead', 'a', 'b', 'c'})
        self.assertIn('--task b', found['b'][0][1]['command'])

    def test_only_tool_messages_are_results(self):
        self.assertEqual(results(dict(messages=[dict(role='user', content='x'), dict(role='tool', content='y')])), ['y'])

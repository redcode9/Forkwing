import unittest
from bench.two_workers import decisions, verify_native


def spawn(child):
    return {'type': 'item.completed', 'item': {'type': 'collab_tool_call',
        'tool': 'spawn_agent', 'status': 'completed', 'sender_thread_id': 'root',
        'receiver_thread_ids': [child]}}


class TwoWorkers(unittest.TestCase):
    def test_planner_comparison(self):
        result = decisions()
        self.assertEqual([(a['action'], a['task']) for a in result['separate']['actions']],
                         [('spawn', 'api'), ('spawn', 'ui')])
        self.assertEqual([(a['action'], a['task']) for a in result['shared']['actions']],
                         [('local', 'api')])

    def test_unexpected_provider_thread_blocks_even_without_spawn_event(self):
        with self.assertRaises(ValueError):
            verify_native(decisions()['shared'], [{'type': 'thread.started', 'thread_id': 'root'}],
                          ['root', 'unknown'])

    def test_event_correlation_and_rejection(self):
        plans = decisions()
        start = {'type': 'thread.started', 'thread_id': 'root'}
        events = [start, spawn('a'), spawn('b')]
        self.assertEqual(verify_native(plans['separate'], events, ['root', 'a', 'b'])['spawn_count'], 2)
        self.assertEqual(verify_native(plans['shared'], [start], ['root'])['spawn_count'], 0)
        for bad, requests in [(events[:-1], ['root', 'a']),
                              ([start, spawn('a'), spawn('a')], ['root', 'a']),
                              (events, ['root', 'a']),
                              ([start, spawn('root'), spawn('b')], ['root', 'b'])]:
            with self.assertRaises(ValueError):
                verify_native(plans['separate'], bad, requests)
        with self.assertRaises(ValueError):
            verify_native(plans['shared'], events, ['root', 'a', 'b'])

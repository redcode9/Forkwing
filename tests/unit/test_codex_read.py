import json
import unittest

from bench.codex_read import agents, is_complete, reports

RESULT = '1 command(s), base abc1234; logs: /tmp/x\nOK\nResult: nothing new fails\n'


def lines(*events):
    return '\n'.join(map(json.dumps, events))


def report(name):
    return {'payload': {'type': 'agent_message', 'author': name, 'content': [{'text': 'Message Type: FINAL_ANSWER'}]}}


def ran(command, output=RESULT):
    return {'payload': {'type': 'item_completed', 'item': {'command': ['/bin/zsh', '-lc', command], 'aggregated_output': output}}}


class CodexRead(unittest.TestCase):
    def test_only_a_check_with_related_tests_and_a_result_counts(self):
        self.assertTrue(is_complete('python3 x/check.py --all', RESULT))
        self.assertTrue(is_complete('python3 x/check.py "pytest --alone"', RESULT))
        self.assertFalse(is_complete('python3 x/check.py --task 1 "pytest -q"', RESULT))
        self.assertFalse(is_complete('python3 x/check.py --all', 'usage: check.py'))
        self.assertFalse(is_complete('cat x/other.py', RESULT))

    def test_the_check_must_follow_the_last_report(self):
        check = ran('python3 x/check.py --all')
        self.assertEqual(reports(lines(report('a'), check, report('b')), 2), (2, False))
        self.assertEqual(reports(lines(report('a'), report('b'), check), 2), (2, True))
        self.assertEqual(reports(lines(check), 0), (0, False))

    def test_the_lead_and_its_agents_are_read_from_the_stream(self):
        start = {'type': 'item.completed', 'item': {'tool': 'spawn_agent', 'status': 'completed', 'receiver_thread_ids': ['b']}}
        failed = {'type': 'item.completed', 'item': {'tool': 'spawn_agent', 'status': 'failed', 'receiver_thread_ids': ['c']}}
        self.assertEqual(agents(lines({'type': 'thread.started', 'thread_id': 'a'}, start, failed)), ('a', {'b'}))


if __name__ == '__main__':
    unittest.main()

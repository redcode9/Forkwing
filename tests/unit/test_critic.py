import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bench import critic


class Critic(unittest.TestCase):
    def test_isolate_one_project_and_keep_missing_rows(self):
        with tempfile.TemporaryDirectory() as name:
            data = Path(name)
            folder = data / 'next/critic-input/final'
            folder.mkdir(parents=True)
            folder.joinpath('run.diff').write_text(''.join(
                f'diff --git a/project-{n:02}/f b/project-{n:02}/f\n@@ -0,0 +1 @@\n+value {n}\n'
                for n in (1, 2)))
            rows = [dict(file='final/run.diff', project=2), dict(file='backlog/run.diff', project=1)]
            self.assertEqual(critic.restore(rows, data), ['backlog/run.diff'])
            self.assertEqual(rows[0]['change'], 'diff --git a/f b/f\n@@ -0,0 +1 @@\n+value 2\n')

    def test_only_visible_fields_and_one_replay_before_control(self):
        row = dict(number=4, solved=False, build=1, request='req', change='candidate', tests='pytest summary',
                   reference='secret', mode='workflow')
        reply = json.dumps(dict(input=2, expected=4, python='def observe(case): return case'))

        def ask(host, text, deadline):
            self.assertEqual(json.loads(text.splitlines()[-1]),
                             dict(request='req', change='candidate', tests='pytest summary'))
            self.assertNotIn('secret', text)
            return .1, reply

        for status in ('pass', 'error', 'fail'):
            with patch.object(critic, 'check', side_effect=[dict(status=status), dict(status='pass')]) as run:
                result = critic.trial(row, None, 'claude', ask)
                expected = ['candidate', 'secret'] if status == 'fail' else ['candidate']
                self.assertEqual([call.args[1] for call in run.call_args_list], expected)
                self.assertEqual(critic.finding(result), status == 'fail')
                self.assertFalse(critic.confirmed(result, {}))

    def test_costs_and_wrong_model(self):
        output = dict(modelUsage={'claude-sonnet-5-6': {}}, total_cost_usd=.01, result='null')
        self.assertEqual(critic.receipt('claude', json.dumps(output)), (.01, 'null'))
        with self.assertRaises(ValueError):
            critic.receipt('claude', json.dumps(dict(output, modelUsage={})))
        usage = dict(input_tokens=1000, cached_input_tokens=500, output_tokens=100)
        lines = [dict(type='item.completed', item=dict(type='agent_message', text='null')),
                 dict(type='turn.completed', usage=usage)]
        self.assertAlmostEqual(critic.receipt('codex', '\n'.join(map(json.dumps, lines)))[0], .0082)

    def test_same_fault_or_blind_answer_required(self):
        r = dict(change=dict(status='fail'), reference=dict(status='fail'), test=dict(expected=0))
        review = dict(valid=True, reason='checked')
        self.assertFalse(critic.confirmed(r, review))
        self.assertFalse(critic.confirmed(r, dict(review, required=False)))
        self.assertTrue(critic.confirmed(r, dict(review, required=0)))
        self.assertFalse(critic.confirmed(dict(r, change=dict(status='error')), dict(review, required=0)))

    def test_fixed_limits_and_no_pooling(self):
        results = [dict(id=i, solved=i >= 7, build=1, usd=.20, seconds=90) for i in range(21)]
        for i in (0, 1, 2, 3, 7, 8):
            results[i].update(change=dict(status='fail'), reference=dict(status='pass'))
        decisions = {i: dict(valid=True, reason='verified') for i in range(21)}
        self.assertEqual(critic.score(results, {})['status'], 'pending')
        self.assertEqual(critic.score(results, decisions)['status'], 'pass')
        for change in (dict(usd=.20001), dict(seconds=90.01), dict(usd=None), dict(change=dict(status='fail'))):
            self.assertEqual(critic.score(results[:-1] + [dict(results[-1], **change)], decisions)['status'], 'fail')
        decisions[0]['valid'] = False
        self.assertEqual(critic.score(results, decisions)['status'], 'fail')
        with self.assertRaises(ValueError):
            critic.score(results[:-1], decisions)

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bench import critic


class Critic(unittest.TestCase):
    def test_manifest_uses_longest_balanced_prefix(self):
        plan = json.loads(critic.MANIFEST.read_text())
        rows = plan['sessions']
        for group in (rows[::2], rows[1::2]):
            self.assertEqual([r['rank'] for r in group], sorted(critic.digest(r['session']) for r in group))
        self.assertTrue(all(r['faulty'] for r in rows[::2]))
        self.assertTrue(all(not r['faulty'] for r in rows[1::2]))
        n = 2 * plan['selected_pairs']
        for limit, fits in [(n, True), (n+2, False)]:
            largest = max(sum(r['micro_usd'][h] for r in rows[:limit]) for h in critic.MODELS)
            self.assertEqual(largest <= critic.LIMIT, fits)
        faults = [t for r in rows[:n] for t in r['faulty']]
        self.assertEqual((n, sum(r['count'] for r in rows[:n]), len(faults), len(set(faults))), (18, 103, 9, 5))

    def test_redact_credits_but_keep_decorators(self):
        text = '+author:\n+  - [example]\n+@pytest.mark.parametrize\n'
        self.assertEqual(critic.redact(text), '+[credit removed]\n+@pytest.mark.parametrize\n')

    def test_one_call_and_only_visible_fields(self):
        task = dict(ticket='a', faulty=False, request='req', change='candidate', tests='pytest summary',
                    base='base', reference='secret')
        row = dict(key='session', build=1, change='whole diff', tickets=[task, dict(task, ticket='b', faulty=True)])
        test = dict(input=2, expected=4, python='def observe(case): return case')

        def ask(host, text, deadline):
            project = dict(request='req', tests='pytest summary')
            self.assertEqual(json.loads(text.splitlines()[-1]),
                             dict(projects={'project-01': project, 'project-02': project}, change='whole diff'))
            self.assertNotIn('secret', text)
            return .1, json.dumps([dict(test, project=i) for i in [2, 1]])

        for status in ('pass', 'error', 'fail'):
            outcomes = [dict(status='pass'), dict(status=status), dict(status='pass')]
            with patch.object(critic, 'check', side_effect=outcomes) as run:
                result = critic.trial(row, Path('.'), 'claude', ask)
                expected = ['candidate', 'candidate'] + (['secret'] if status == 'fail' else [])
                self.assertEqual([call.args[1] for call in run.call_args_list], expected)
                self.assertEqual(critic.finding(result['tickets'][1]), status == 'fail')
                self.assertFalse(critic.confirmed(result['tickets'][1], {}))

        for projects in [[0], [3], [True], [1, 1]]:
            with self.assertRaises(ValueError):
                critic.parse(json.dumps([dict(test, project=i) for i in projects]), 2)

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

    def test_session_limits_and_distinct_ticket_rates(self):
        records = [dict(id=i, ticket=str(i) if i < 10 else 'repeat', faulty=i < 9) for i in range(103)]
        for i in [*range(6), *range(9, 22)]:
            records[i].update(change=dict(status='fail'), reference=dict(status='pass'))
        small = dict(tickets=records[:3], build=1, usd=.20, seconds=27)
        results = [small] + [dict(tickets=records[i:i+10], build=1, usd=.01, seconds=90)
                             for i in range(3, 103, 10)]
        decisions = {i: dict(valid=True, reason='verified') for i in range(103)}
        self.assertEqual(critic.score(results, {})['status'], 'pending')
        score = critic.score(results, decisions)
        self.assertEqual(score['status'], 'pass')
        self.assertEqual(score['alarms']['found'], 13)
        self.assertAlmostEqual(score['alarms']['mean_rate'], (1+12/93)/2)
        for change in (dict(usd=.20001), dict(seconds=27.01), dict(usd=None), dict(error='timeout')):
            self.assertEqual(critic.score([dict(small, **change)] + results[1:], decisions)['status'], 'fail')
        decisions[0]['valid'] = False
        self.assertEqual(critic.score(results, decisions)['status'], 'fail')
        decisions[0]['valid'] = True
        records[22].update(change=dict(status='fail'))
        self.assertEqual(critic.score(results, decisions)['status'], 'fail')

    def test_reserved_and_changed_results(self):
        row = dict(key='s', build=1, tickets=[dict(ticket='a', faulty=True), dict(ticket='b', faulty=False)])
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'run.json'
            path.touch()
            result = critic.read_result(path, row, 'codex')
            self.assertEqual(critic.score([result], {})['status'], 'fail')
            self.assertEqual(len(result['tickets']), 2)
            result.update(build=1)
            critic.identify(result)
            path.write_text(json.dumps(result))
            self.assertEqual(critic.read_result(path, row, 'codex')['error'], 'interrupted')
            result['usd'] = .01
            path.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                critic.read_result(path, row, 'codex')

    def test_resume_budget_and_blind_packet(self):
        ticket = dict(ticket='a', faulty=True, base='base', request='req', change='diff', reference='secret')
        rows = [dict(key=str(n), tickets=[ticket], change='diff', build=1) for n in range(2)]
        estimate = dict(micro_usd={host: 100000 for host in critic.MODELS})
        manifest = dict(sessions=[estimate, estimate])
        reply = json.dumps([dict(project=1, input=2, expected=4, python='def observe(case): return case')])
        with tempfile.TemporaryDirectory() as name, patch.object(critic, 'OUT', Path(name)), \
                patch.object(critic.shutil, 'which', return_value=True), patch.object(critic, 'archive'), \
                patch.object(critic, 'tests', return_value='summary'), patch('sys.stdout'), \
                patch.object(critic, 'reader', return_value=(7.95, reply)) as ask, \
                patch.object(critic, 'check', return_value=dict(status='fail', actual=3)):
            for _ in range(2):
                critic.run(rows, Path(name), manifest, list(critic.MODELS))
            self.assertEqual(ask.call_count, 2)
            for host in critic.MODELS:
                saved = critic.read_result(Path(name) / f'{host}-02.json', rows[1], host)
                self.assertEqual(saved['error'], 'budget stop')
            packets = list(Path(name).glob('blind-*.json'))
            self.assertEqual(len(packets), 2)
            for packet in packets:
                self.assertEqual(json.loads(packet.read_text()), dict(request='req', input=2))

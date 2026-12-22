import json
import random
import unittest

from bench.compare import matrix
from bench.local_pilot import MANIFEST
from bench.pilot_report import complete, differences, feasibility, skills, summarize
from bench.runner import digest


def rows(wins='E', **changes):
    base = dict(seconds=100., tokens=500000, tokens_complete=True, conflict=False, workers=0, tools={}, model_calls=2,
                skills=[], manifest=digest(MANIFEST))
    fast = dict(seconds=1., tokens=1000)
    return [dict(base, **(fast if arm in wins else {}), task=t, rep=r, arm=arm, success=arm in wins,
                 outcome='passed' if arm in wins else 'timeout', **changes) for t, r, arm in matrix(MANIFEST)]


class PilotReportTests(unittest.TestCase):
    def test_every_planned_run_is_required_once(self):
        data = rows()
        complete(data)
        for broken in (data[1:], data + data[:1], [dict(data[0], manifest='x')] + data[1:]):
            with self.assertRaises(ValueError):
                complete(broken)

    def test_failures_stay_in_the_totals(self):
        data = rows()
        found = summarize(data)
        self.assertEqual((found['A']['runs'], found['A']['outcomes']), (24, {'timeout': 24}))
        self.assertEqual((found['A']['tokens'], found['A']['tokens_per_success']), (24 * 500000, None))
        self.assertEqual(found['E']['tokens_per_success'], 1000)
        data[0].update(tokens=None, tokens_complete=False)
        self.assertIsNone(summarize(data)[data[0]['arm']]['tokens'])

    def test_paired_differences_use_the_existing_analysis(self):
        found = differences(rows(), samples=20)
        self.assertTrue(found['eligible'], found['reasons'])
        self.assertEqual(found['comparisons']['A']['failure_rate']['difference_e_minus_arm'], -1)
        self.assertIsNone(found['comparisons']['A']['tokens']['difference_e_minus_arm'])

    def test_no_advantage_never_looks_feasible(self):
        tie = feasibility(rows(wins='ABCDE'), MANIFEST['limits'], sizes=(300,), studies=5)
        self.assertEqual(tie['sizes'][300]['joint'], 0)
        self.assertGreater(tie['sizes'][300]['minimum_model_hours'], 0)
        unknown = feasibility([dict(r, tokens=None) for r in rows()], MANIFEST['limits'])
        self.assertEqual(unknown['status'], 'unknown')

    def test_noise_in_a_small_pilot_is_not_an_effect(self):
        # Both arms succeed half of the time. Only the draw of repetitions differs.
        rng = random.Random(3)
        data = [dict(r, success=rng.random() < .5, seconds=rng.uniform(50, 250), tokens=rng.randrange(9000, 90000))
                for r in rows()]
        size = feasibility(data, MANIFEST['limits'], sizes=(1000,), studies=40)['sizes'][1000]
        self.assertLess(size['joint'], .3)
        self.assertTrue(0 < size['C']['quality'] < 1 or 0 < size['B']['quality'] < 1)

    def test_impossible_endpoints_are_named(self):
        found = feasibility(rows(), MANIFEST['limits'], sizes=(40,), studies=2)
        self.assertEqual(found['cannot_pass'], {'B': ['no conflicts to reduce', 'no successes'],
                                                'C': ['no conflicts to reduce', 'no successes']})

    def test_token_use_above_the_limit_is_unknown(self):
        data = rows()
        data[0]['tokens'] = MANIFEST['limits']['tokens'] + 1
        self.assertEqual(feasibility(data, MANIFEST['limits'])['status'], 'unknown')

    def test_all_failing_arms_are_not_called_equal(self):
        found = differences([dict(r, success=False) for r in rows()], samples=20)['comparisons']['A']['failure_rate']
        self.assertEqual((found['difference_e_minus_arm'], found['ci95']), (0, None))

    def test_only_requested_skills_are_listed(self):
        def call(name, arguments):
            part = dict(index=0, function=dict(name=name, arguments=arguments))
            return dict(body='data: ' + json.dumps(dict(choices=[dict(delta=dict(tool_calls=[part]))])))
        found = skills(dict(calls=[call('skill', '{"name": "forkwing"}'), call('skill', '{'), call('read', '{}')]))
        self.assertEqual(found, ['forkwing', 'unreadable'])


if __name__ == '__main__':
    unittest.main()

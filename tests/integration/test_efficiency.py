import json
import unittest
from pathlib import Path

from bench.compare import efficiency, matrix
from bench.runner import digest


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        m = self.m = json.loads(Path('bench/manifests/compare.json').read_text())
        m.update(tasks=[f't{i}' for i in range(40)], repetitions=5, synthetic=False,
                 host='host', model='model', reasoning='medium', scenario='fixed-end-to-end',
                 preregistered=True, held_out=True)
        m['categories'] = {t: 'local' if i < 10 else 'split' for i, t in enumerate(m['tasks'])}
        m['limits'].update(tokens=1000, cost=1)
        m['arms']['A']['revision'] = 'a' * 40
        frozen = digest(m)
        self.rows = [dict(manifest=frozen, task=t, rep=r, arm=a, synthetic=False, critical=False,
                          external_failure=False, host='host', model='model', reasoning='medium',
                          provenance=f'{t}-{r}', success=True, seconds=2, tokens_complete=True,
                          tokens=80 if a == 'E' else 100, skills=m['arms'][a]['skills'],
                          revision=m['arms'][a]['revision']) for t, r, a in matrix(m)]

    def test_both_competitors_required(self):
        report = efficiency(self.m, self.rows)
        self.assertEqual(report['status'], 'meets efficiency margins on declared data')
        self.assertEqual(set(report['comparisons']), {'B', 'C'})
        for row in self.rows:
            if row['arm'] == 'C':
                row['tokens'] = 75
        report = efficiency(self.m, self.rows)
        self.assertEqual(report['status'], 'inconclusive')
        self.assertTrue(report['comparisons']['B']['meets_margins'])
        self.assertFalse(report['comparisons']['C']['meets_margins'])

    def test_strict_token_boundary(self):
        for row in self.rows:
            if row['arm'] == 'E':
                row['tokens'] = 85
        self.assertEqual(efficiency(self.m, self.rows)['status'], 'inconclusive')

    def test_fewer_tokens_cannot_offset_failures(self):
        for row in self.rows:
            if row['arm'] == 'E' and row['rep'] == 0:
                row.update(success=False, tokens=1)
        report = efficiency(self.m, self.rows)
        self.assertLess(report['comparisons']['B']['token_ratio']['ci95'][1], .85)
        self.assertEqual(report['status'], 'inconclusive')

    def test_insufficient_evidence(self):
        for key, value in dict(synthetic=True, critical=True, external_failure=True,
                               tokens_complete=False, skills=['other'], provenance=' ',
                               reasoning='low', model='different', host='other',
                               revision='f' * 40, seconds=None, tokens=1001, cost=2).items():
            with self.subTest(key=key):
                rows = [dict(self.rows[0], **{key: value}), *self.rows[1:]]
                self.assertEqual(efficiency(self.m, rows)['status'], 'inconclusive')
        for change in (dict(held_out=False), dict(preregistered=False), dict(synthetic=True),
                       dict(categories={}), dict(scenario='free')):
            m = dict(self.m, **change)
            frozen = digest(m)
            rows = [dict(r, manifest=frozen) for r in self.rows]
            self.assertEqual(efficiency(m, rows)['status'], 'inconclusive')

    def test_small_pilot_cannot_qualify(self):
        for n, reps in [(39, 5), (40, 4)]:
            tasks = self.m['tasks'][:n]
            m = dict(self.m, tasks=tasks, repetitions=reps,
                     categories={t: 'local' for t in tasks})
            frozen = digest(m)
            rows = [dict(r, manifest=frozen) for r in self.rows if r['task'] in tasks and r['rep'] < reps]
            self.assertEqual(efficiency(m, rows)['status'], 'inconclusive')

    def test_pilot_reuse_and_manifest_drift(self):
        self.m['categories']['t0'] = 'split'
        self.assertIn('records do not match the frozen manifest', efficiency(self.m, self.rows)['reasons'])
        self.m['tasks'][0] = 'minimal'
        self.m['categories']['minimal'] = self.m['categories'].pop('t0')
        frozen = digest(self.m)
        for row in self.rows:
            row['manifest'] = frozen
            if row['task'] == 't0':
                row['task'] = 'minimal'
        self.assertIn('pilot task IDs cannot enter confirmation', efficiency(self.m, self.rows)['reasons'])

    def test_no_successful_comparator(self):
        for row in self.rows:
            if row['arm'] == 'B':
                row['success'] = False
        report = efficiency(self.m, self.rows)
        self.assertIsNone(report['comparisons']['B']['token_ratio'])
        self.assertEqual(report['status'], 'inconclusive')


class CompetitiveTests(unittest.TestCase):
    def setUp(self):
        from bench.competitive import assess
        self.assess = assess
        fixture = EfficiencyTests()
        fixture.setUp()
        self.m = fixture.m
        self.m.update(repositories={t: t for t in self.m['tasks']},
                      analysis='repository-hoeffding-v1')
        self.rows = fixture.rows
        for row in self.rows:
            row.update(cost_complete=True, cost=.2, conflict=False)
        self.freeze()

    def freeze(self):
        frozen = digest(self.m)
        for row in self.rows:
            row['manifest'] = frozen

    def test_ties_and_repeats_are_not_evidence(self):
        result = self.assess(self.m, self.rows)
        self.assertEqual(result['status'], 'inconclusive')
        self.assertAlmostEqual(result['effective_repositories'], 30)
        self.assertLess(result['comparisons']['B']['success_difference_lower'], 0)
        self.assertIsNone(result['comparisons']['B']['per_success_ratio_upper']['tokens'])
        self.assertEqual(result['arms']['E']['per_success']['tokens'], 80)
        self.assertEqual(result, self.assess(self.m, self.rows[::-1]))

    def test_cluster_dependence(self):
        before = self.assess(self.m, self.rows)
        self.m['repositories'] = self.m['categories']
        self.freeze()
        after = self.assess(self.m, self.rows)
        self.assertAlmostEqual(after['effective_repositories'], 2)
        self.assertLess(after['comparisons']['C']['success_difference_lower'],
                        before['comparisons']['C']['success_difference_lower'])

    def test_incomplete_telemetry(self):
        for change in [dict(cost_complete=False), dict(conflict=None), dict(tokens_complete=False),
                       dict(critical=True), dict(synthetic=True)]:
            rows = [dict(self.rows[0], **change), *self.rows[1:]]
            self.assertFalse(self.assess(self.m, rows)['comparisons'])

    def test_asymmetric_competitors(self):
        from bench.competitive import bounds
        e = dict(success=.95, tokens=20, seconds=1, cost=.2, conflict=.01)
        b = dict(success=.7, tokens=80, seconds=8, cost=.8, conflict=.5)
        limits = dict(tokens=100, seconds=10, cost=1)
        report = bounds(dict(E=e, B=b, C=e), limits, .0001)
        self.assertTrue(all(report['B']['meets'].values()))
        self.assertFalse(any(report['C']['meets'].values()))

import math
import random
import unittest

from bench.betting import lower, upper
from bench.competitive import assess, betting_bounds, bounds
from bench.power_screen import parameters, screen

ALPHA = .05 / 15


class BoundTests(unittest.TestCase):
    def test_rejects_unusable_input(self):
        for values in ([], [1.2], [-.1], [math.nan], [None], [True]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                lower(values, ALPHA)
        for alpha in (0, 1, math.nan):
            with self.assertRaises(ValueError):
                lower([.5], alpha)

    def test_extremes_never_claim_certainty(self):
        # Zero observed conflicts cannot prove a zero conflict rate.
        self.assertEqual(lower([0.] * 50, ALPHA), 0)
        self.assertGreater(upper([0.] * 50, ALPHA), .05)
        self.assertLess(lower([1.] * 50, ALPHA), .95)
        self.assertEqual(lower([1.], ALPHA), 0)

    def test_reflection(self):
        xs = [.1, .4, .9, .3] * 10
        self.assertAlmostEqual(upper(xs, ALPHA), 1 - lower([1-x for x in xs], ALPHA))

    def test_miscoverage_stays_below_alpha(self):
        # A large alpha makes an invalid bound visible with few draws.
        rng = random.Random(4)
        for draw, mean in ((lambda: float(rng.random() < .02), .02),
                           (lambda: float(rng.random() < .7), .7),
                           (lambda: rng.random() ** 9, .1)):
            for bound, sign in ((lower, 1), (upper, -1)):
                misses = sum(sign * (bound([draw() for _ in range(60)], .1) - mean) > 1e-9
                             for _ in range(400))
                # Four standard errors above a true 10% rate.
                self.assertLess(misses / 400, .1 + 4 * math.sqrt(.09 / 400))

    def test_low_variance_beats_hoeffding(self):
        xs = [.28, .32] * 60
        self.assertGreater(lower(xs, ALPHA), .3 - math.sqrt(math.log(1/ALPHA) / 240))


def study(clusters=200, **changes):
    base = dict(success=.7, seconds=7, tokens=70, cost=.7, conflict=.1)
    values = {a: {k: [float(v)] * clusters for k, v in base.items()} for a in 'BCE'}
    for field, value in changes.items():
        values['E'][field] = [float(value)] * clusters
    return values


class JointBoundTests(unittest.TestCase):
    limits = dict(seconds=10, tokens=100, cost=1)

    def test_same_result_shape_and_no_tie_wins(self):
        result = betting_bounds(study(), self.limits)
        old = bounds({a: {k: v[0] for k, v in f.items()} for a, f in study().items()}, self.limits, 1/200)
        for arm in 'BC':
            self.assertEqual(set(result[arm]), set(old[arm]))
            self.assertFalse(any(result[arm]['meets'].values()))

    def test_one_failed_endpoint_blocks(self):
        good = dict(success=.95, seconds=2, tokens=15, cost=.15, conflict=0)
        self.assertTrue(all(all(r['meets'].values())
                            for r in betting_bounds(study(1500, **good), self.limits).values()))
        bad = betting_bounds(study(1500, **dict(good, conflict=.1)), self.limits)
        self.assertFalse(bad['B']['meets']['conflicts'])

    def test_missing_repository_is_an_error(self):
        values = study(20)
        values['B']['success'].pop()
        with self.assertRaises(ValueError):
            betting_bounds(values, self.limits)

    def test_edges_sit_on_the_margin(self):
        for name, margin in (('success_edge', .05), ('conflict_edge', 0), ('token_edge', .85)):
            truth = parameters(name)
            b, e = truth['B'], truth['E']
            observed = dict(success_edge=e['success'] - b['success'],
                            conflict_edge=e['conflict'] - b['conflict'],
                            token_edge=(e['tokens'] / e['success']) / (b['tokens'] / b['success']))
            self.assertAlmostEqual(observed[name], margin)

    def test_screen_reports_both_methods_on_the_same_draws(self):
        report = screen(seed=3, studies=3, clusters=20)
        for row in report['scenarios'].values():
            self.assertEqual(set(row['methods']), {'hoeffding', 'betting'})


def campaign(tasks_by_repo, analysis='repository-betting-v1'):
    """Two repositories per class unless a caller unbalances the design."""
    from bench.runner import digest
    tasks = [t for ts in tasks_by_repo.values() for t in ts]
    m = dict(schema_version=1, seed=1, repetitions=5, tasks=tasks,
             arms={a: dict(skills=[], revision='a'*40) for a in 'ABCDE'},
             limits=dict(seconds=10, tokens=100, cost=1), host='h', model='m', reasoning='r',
             scenario='fixed-end-to-end', synthetic=False, preregistered=True, held_out=True,
             categories={t: 'bug' if t.endswith('0') else 'feature' for t in tasks},
             repositories={t: r for r, ts in tasks_by_repo.items() for t in ts}, analysis=analysis)
    rows = [dict(task=t, rep=i, arm=a, host='h', model='m', revision='a'*40, provenance=f'{t}-{i}',
                 reasoning='r', skills=[], manifest=digest(m), success=True, seconds=1., tokens=10,
                 cost=.1, tokens_complete=True, cost_complete=True, conflict=False, critical=False,
                 synthetic=False, external_failure=False)
            for t in tasks for i in range(5) for a in 'ABCDE']
    return m, rows


class DesignTests(unittest.TestCase):
    def test_balanced_repositories_are_assessed(self):
        m, rows = campaign({f'r{i}': [f't{i}_0', f't{i}_1'] for i in range(20)})
        result = assess(m, rows)
        self.assertEqual(result.get('reasons', []), [])
        self.assertEqual(result['status'], 'inconclusive')
        self.assertEqual(result['analysis'], 'repository-betting-v1')

    def test_unbalanced_repositories_are_ineligible(self):
        layout = {f'r{i}': [f't{i}_0', f't{i}_1'] for i in range(20)}
        layout['r0'].append('extra_1')
        self.assertIn('requires the same class mix in every repository', assess(*campaign(layout))['reasons'])

    def test_unknown_analysis_is_ineligible(self):
        m, rows = campaign({f'r{i}': [f't{i}_0', f't{i}_1'] for i in range(20)}, 'whatever-wins')
        self.assertIn('freeze the repository analysis before collection', assess(m, rows)['reasons'])

import unittest
from bench.paired import analyze


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {'tasks': ['one', 'two'], 'repetitions': 2, 'host': 'h', 'model': 'm',
                         'arms': {a: {'revision': a.lower() * 40} for a in 'ABCDE'}}
        self.rows = [dict(task=t, rep=r, arm=a, host='h', model='m', revision=a.lower() * 40,
                          provenance='p', tokens_complete=True, cost_complete=True, success=True, seconds=2, tokens=4, cost=1)
                     for t in self.manifest['tasks'] for r in range(2) for a in 'ABCDE']

    def test_equal_and_deterministic(self):
        result = analyze(self.manifest, self.rows, samples=30)
        self.assertEqual(result, analyze(self.manifest, self.rows, samples=30))
        # Identical tasks give a zero-width interval, which would look like proven equality.
        self.assertEqual(result['comparisons']['A']['tokens'], {'difference_e_minus_arm': 0, 'ci95': None})

    def test_missing_and_unpinned(self):
        self.assertFalse(analyze(self.manifest, self.rows[:-1])['eligible'])
        self.manifest['arms']['A']['revision'] = None
        self.assertFalse(analyze(self.manifest, self.rows)['eligible'])

    def test_missing_usage(self):
        self.rows[0]['tokens'] = None
        self.assertIsNone(analyze(self.manifest, self.rows, samples=30)['comparisons']['A']['tokens']['difference_e_minus_arm'])

    def test_partial_child_coverage(self):
        self.rows[0]['tokens_complete'] = False
        report = analyze(self.manifest, self.rows, samples=30)
        self.assertEqual(report['coverage']['A']['tokens'], 3)
        self.assertIsNone(report['comparisons']['A']['tokens']['difference_e_minus_arm'])

    def test_failures_count_toward_usage(self):
        self.rows[0]['success'] = False
        report = analyze(self.manifest, self.rows, samples=30)
        self.assertAlmostEqual(report['comparisons']['A']['tokens']['difference_e_minus_arm'], 4 - 16/3)

    def test_mixed_git_formats(self):
        for pin, expected in [('e' * 64, True), ('0' * 64, False), ('e' * 63, False),
                              ('E' * 64, False), ('e' * 41, False)]:
            self.manifest['arms']['E']['revision'] = pin
            for row in self.rows:
                if row['arm'] == 'E':
                    row['revision'] = pin
            self.assertEqual(analyze(self.manifest, self.rows, samples=10)['eligible'], expected)

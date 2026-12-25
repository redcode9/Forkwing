import json
import unittest

from bench.broken_results import broken, chance, merge, near, sessions, test_file
from bench.workflows import ROOT


class BrokenResults(unittest.TestCase):
    def test_a_test_that_the_reference_breaks_too_does_not_count(self):
        base = {'a.test_a::x': 'passed', 'a.test_a::y': 'passed'}
        bad = {'a.test_a::x': 'failed', 'a.test_a::y': 'failed'}
        self.assertEqual(broken(base, {**base, 'a.test_a::y': 'failed'}, bad, bad), ['a.test_a::x'])
        self.assertEqual(broken(base, base, bad, base), [])

    def test_a_test_that_fails_only_after_others_is_judged_alone(self):
        whole, alone = {'a': 'passed', 'b': 'failed'}, {'a': 'failed', 'b': 'passed', 'c': 'passed'}
        self.assertEqual(merge(whole, {**whole, 'new': 'passed'}, alone),
                         {'a': 'passed', 'b': 'passed', 'c': 'passed', 'new': 'passed'})

    def test_sessions_are_compared_and_not_tickets(self):
        rows = [dict(run=run, mode='named', broken=b) for run, b in (('x', []), ('x', ['t']), ('y', None), ('z', []))]
        self.assertEqual(sessions(rows, 'named'), [0, 1, 1])
        self.assertEqual(chance([0, 0], [1, 1]), 1 / 6)
        self.assertEqual(chance([1, 1], [1, 1]), 1)

    def test_names_become_paths(self):
        self.assertEqual(test_file('::test.units.a.test_b'), 'test/units/a/test_b.py')
        self.assertEqual(test_file('test.units.a.test_b.TestC::test_d'), 'test/units/a/test_b.py')
        self.assertEqual(near(['lib/ansible/modules/network/f5/x.py', 'lib/ansible/cli/a.py']), ['test/units/modules/network/f5'])

    def test_the_report_matches_the_records(self):
        rows = [json.loads(line) for line in (ROOT / 'docs/broken-results.jsonl').read_text().splitlines()]
        text = (ROOT / 'docs/broken-results.md').read_text()
        for name, mode in (('Agent alone', 'without'), ('Forkwing', 'named'), ('Superpowers', 'superpowers')):
            mine = [r for r in rows if r['mode'] == mode and r['broken'] is not None]
            self.assertIn(f"| {name} | {len(mine)} | {sum(bool(r['broken']) for r in mine)} |", text)
        found = [r for r in rows if r['broken']]
        named = sum(r['check']['named'] == r['files'] for r in found)
        outside = sum(set(r['files']) - set(r['check']['touched']) != set() for r in found)
        self.assertIn(f'all {named} of {len(found)}', text)
        self.assertIn(f'In {outside} of them', text)

import copy
import json
import unittest
from pathlib import Path

from bench.compare import EXPECTED, matrix, preflight, compare


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(Path('bench/manifests/compare.json').read_text())

    def test_schedule_deterministic_and_balanced(self):
        rows = matrix(self.manifest)
        self.assertEqual(rows, matrix(self.manifest))
        self.assertEqual(len(rows), 120)
        self.assertEqual(set(row[2] for row in rows), set(EXPECTED))

    def test_preflight_fails_closed(self):
        with self.assertRaises(ValueError):
            preflight(self.manifest, EXPECTED, {})
        m = copy.deepcopy(self.manifest)
        for arm in m['arms'].values():
            arm['revision'] = 'a' * 40
        m.update(host='host', model='model')
        m['limits'].update(tokens=1, cost=1)
        pins = {a: m['arms'][a]['revision'] for a in EXPECTED}
        preflight(m, EXPECTED, pins)
        with self.assertRaises(ValueError):
            preflight(m, {}, pins)
        m['limits']['cost'] = None
        with self.assertRaises(ValueError):
            preflight(m, EXPECTED, pins)

    def test_external_records(self):
        rows = [dict(task=t, rep=r, arm=a, host="one", success=True,
                     tokens=None, cost=None) for t, r, a in matrix(self.manifest)]
        rows[0]["host"] = "two"
        report = compare(self.manifest, rows)
        self.assertEqual(len(report["cross_host"]), 1)
        self.assertEqual(len(report["same_host"]), 23)
        self.assertEqual(report["usage_coverage"]["tokens"], 0)
        for bad in (rows[:-1], rows + [rows[0]], rows[:-1] + [dict(rows[-1], cost=-1)]):
            with self.assertRaises(ValueError):
                compare(self.manifest, bad)

    def test_revision_mismatch(self):
        m = copy.deepcopy(self.manifest)
        for arm in m['arms'].values():
            arm['revision'] = 'a' * 40
        m.update(host='host', model='model')
        m['limits'].update(tokens=1, cost=1)
        with self.assertRaises(ValueError):
            preflight(m, EXPECTED, {a: 'b' * 40 for a in EXPECTED})

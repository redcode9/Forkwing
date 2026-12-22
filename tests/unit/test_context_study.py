import unittest
from bench.context_study import run


class ContextStudyTests(unittest.TestCase):
    def test_matched_contracts_and_negative_findings(self):
        rows = run()
        self.assertEqual(len(rows), 30)
        self.assertTrue(all(row['failed_checks'] == 0 for row in rows))
        tiny = {(r['method'], r['phase']): r for r in rows if r['task'] == 'tiny'}
        self.assertGreater(tiny['hashes', 'warm']['bytes'], tiny['full', 'warm']['bytes'])
        dynamic = [r for r in rows if r['task'] == 'dynamic' and r['method'] == 'dependencies']
        self.assertEqual(dynamic[0]['missed_initial'], ['plugin.py'])
        self.assertEqual(dynamic[0]['followups'], 1)
        self.assertEqual(dynamic[1]['missed_initial'], [])

    def test_selective_and_static_contract(self):
        rows = run()
        by_key = {(r['task'], r['method'], r['phase']): r for r in rows}
        self.assertEqual(by_key['tiny', 'selective', 'warm']['bytes'], by_key['tiny', 'full', 'warm']['bytes'])
        self.assertLess(by_key['static', 'selective', 'warm']['bytes'], by_key['static', 'full', 'warm']['bytes'])
        self.assertLess(by_key['static', 'dependencies', 'cold']['bytes'], by_key['static', 'full', 'cold']['bytes'])
        self.assertGreater(by_key['dynamic', 'dependencies', 'cold']['initial_failed_checks'], 0)
        self.assertEqual(by_key['dynamic', 'dependencies', 'cold']['failed_checks'], 0)

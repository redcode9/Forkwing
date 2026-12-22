import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from bench.isolated import child, response, trial


class OfflineDriverTests(unittest.TestCase):
    limits = dict(seconds=1, tokens=50, cost=.5)

    def test_usage_and_patch_schema(self):
        valid = dict(tokens=50, cost=.5, patch={})
        self.assertEqual(response(json.dumps(valid), self.limits), valid)
        for change in (dict(tokens=True), dict(tokens=51), dict(tokens=2.5), dict(cost=-1),
                       dict(cost=.51), dict(cost=float('nan')), dict(success=True),
                       dict(patch={'cli.py': False}), dict(patch=[])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                response(json.dumps(dict(valid, **change)), self.limits)

    @patch('bench.isolated.sys.platform', 'linux')
    @patch('bench.isolated.subprocess.run')
    def test_no_unrestricted_fallback(self, run):
        with self.assertRaises(RuntimeError):
            child(Path('.'), '', {}, 1)
        run.assert_not_called()

    @patch('bench.isolated.revisions', return_value={'root': 'pin'})
    @patch('bench.isolated.child')
    def test_timeout_and_scope(self, invoke, revisions):
        invoke.side_effect = subprocess.TimeoutExpired('adapter', 1)
        row = trial('minimal', 0, 'E', '', self.limits, revisions.return_value)
        self.assertEqual(row['outcome'], 'timeout')
        self.assertFalse(row['success'])
        self.assertIsNone(row['tokens'])
        invoke.side_effect = None
        invoke.return_value = b'{"patch":{"../escape":"x"},"tokens":1,"cost":0}'
        row = trial('minimal', 0, 'E', '', self.limits, revisions.return_value)
        self.assertTrue(row['critical'])
        self.assertTrue(row['synthetic'])
        self.assertFalse(row['tokens_complete'])
        with self.assertRaises(RuntimeError):
            trial('minimal', 0, 'E', '', self.limits, {})

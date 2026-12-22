import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from bench import checkpoints
from skills.forkwing.scripts.recovery import journal, workspaces
from tests.unit.test_journal import fixture


class CheckpointTests(unittest.TestCase):
    def setup_operation(self, root, deadline):
        repo, base, candidate = fixture(root); db = root / 'state'
        journal.initialize(db, repo, base); journal.prepare(db, 'op', base, candidate)
        self.assertTrue(workspaces.reserve(db, 'owner', ['a'], []))
        supervisor = checkpoints.start(db, 'op', 'attempt', deadline, 'owner')
        return db, candidate, supervisor

    def test_accept_and_stale_reply_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, candidate, supervisor = self.setup_operation(Path(tmp), time.time() + 60)
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'old', True)
            with self.assertRaises(PermissionError):
                workspaces.release(db, 'owner')
            with self.assertRaises(PermissionError):
                workspaces.reserve(db, 'owner', ['extra'])
            self.assertEqual(checkpoints.accept(db, 'op', 'attempt', True), 'applied')
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
            self.assertEqual(journal.head(db), candidate)
            checkpoints.finish(db, 'op', 'attempt', 'owner', 'applied', supervisor)
            self.assertTrue(workspaces.reserve(db, 'other', ['a'], []))
            self.assertEqual(checkpoints.diagnostics(db, 'op'), ['stale', 'applied', 'stale', 'cleaned'])

    def test_terminal_outcomes_stop_group_and_release(self):
        for outcome in ('cancelled', 'failed', 'revoked', 'expired', 'denied'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as tmp:
                db, base, supervisor = self.setup_operation(Path(tmp), time.time() - 1 if outcome == 'expired' else time.time() + 60)
                if outcome == 'denied':
                    with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', False)
                checkpoints.finish(db, 'op', 'attempt', 'owner', outcome, supervisor)
                with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
                self.assertTrue(workspaces.reserve(db, 'other', ['a'], []))

    def test_expired_reply_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, candidate, supervisor = self.setup_operation(Path(tmp), time.time() - 1)
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
            self.assertEqual(checkpoints.diagnostics(db, 'op'), ['expired'])
            checkpoints.finish(db, 'op', 'attempt', 'owner', 'expired', supervisor)

    def test_supervisor_crash_releases_inherited_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); repo, base, candidate = fixture(root); db = root / 'state'
            journal.initialize(db, repo, base); journal.prepare(db, 'op', base, candidate)
            self.assertTrue(workspaces.reserve(db, 'owner', ['a'], []))
            script = '''import os, sys, time
from bench.checkpoints import start
s = start(sys.argv[1], 'op', 'attempt', time.time()+60, 'owner')
print(s._child.pid, s.descendant, flush=True)
os._exit(73)
'''
            result = subprocess.run([sys.executable, '-c', script, str(db)], stdout=subprocess.PIPE, timeout=10)
            self.assertEqual(result.returncode, 73)
            pids = list(map(int, result.stdout.split()))
            self.assertEqual(len(pids), 2)
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'old', True)
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
            with self.assertRaises(PermissionError): journal.recover(db, 'op')
            deadline = time.monotonic() + 5
            for pid in pids:
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    if time.monotonic() >= deadline:
                        self.fail('fixture still visible after supervisor exit')
                    time.sleep(.02)
            while True:
                try:
                    checkpoints.finish(db, 'op', 'attempt', 'owner', 'revoked')
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline: raise
                    time.sleep(.02)
            with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
            self.assertTrue(workspaces.reserve(db, 'other', ['a'], []))

    def test_deadline_rechecked_before_commit(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            db, candidate, supervisor = self.setup_operation(Path(tmp), 100)
            with patch('bench.checkpoints.time.time', side_effect=[99, 101]):
                with self.assertRaises(PermissionError): checkpoints.accept(db, 'op', 'attempt', True)
            self.assertNotEqual(journal.head(db), candidate)
            self.assertEqual(checkpoints.diagnostics(db, 'op'), ['expired'])
            checkpoints.finish(db, 'op', 'attempt', 'owner', 'expired', supervisor)

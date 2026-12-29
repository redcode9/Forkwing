"""The gate stops an agent that wants to finish before all changes were tested together."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts/check.py'
TEST = 'import unittest, a\nclass T(unittest.TestCase):\n    def test_a(self): self.assertEqual(a.a(), 1)\n'


@unittest.skipUnless(os.name == 'posix', 'check.py needs Linux or macOS')
class Gate(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name, 'project').resolve()
        self.root.mkdir()
        self.env = {**os.environ, 'TMPDIR': folder.name}
        self.git('init', '-q')
        self.write('a.py', 'def a(): return 1\n')
        self.write('test_a.py', TEST)
        self.commit()
        self.write('a.py', 'def a(): return 1  # new\n')

    def write(self, name, text):
        (self.root / name).write_text(text)

    def git(self, *words):
        subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.com', *words], cwd=self.root, check=True, capture_output=True)

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')

    def check(self, *words):
        return subprocess.run([sys.executable, str(CHECK), *words], cwd=self.root, env=self.env, capture_output=True, text=True).returncode

    def task(self):
        return self.check('--task', '01', f'{sys.executable} -m unittest test_a')

    def gate(self, given=None, **more):
        given = json.dumps({'cwd': str(self.root), **more}) if given is None else given
        run = subprocess.run([sys.executable, str(CHECK), '--gate'], cwd='/', input=given, env=self.env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 2 if run.stderr else 0, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        return run.stderr

    def test_a_round_that_nobody_tested_as_a_whole(self):
        self.assertEqual(self.gate(), '')  # work without agents is never stopped
        self.task()
        self.assertIn('nobody tested all changes together', self.gate())
        self.assertEqual(self.gate(stop_hook_active=True), '')  # the host asks a second time: no endless loop
        self.commit()
        self.assertIn('nobody tested all changes together', self.gate())
        self.write('a.py', 'def a(): return 1\n')
        self.task()
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_code_that_changed_after_the_check(self):
        self.task()
        self.check('--all')
        self.write('notes.md', 'only words')
        self.commit()
        self.write('a.py', 'def a(): return 2\n')
        self.assertIn('Code changed after the last complete check', self.gate())
        self.assertEqual(self.gate(), '')

    def test_a_check_that_did_not_pass(self):
        self.write('a.py', 'def a(): return 2\n')
        self.task()
        self.assertEqual(self.check('--all'), 1)
        self.assertIn('did not pass (1 NEW FAIL)', self.gate())
        self.assertEqual(self.gate(), '')

    def test_strange_input_locks_nobody_in(self):
        self.task()
        for given in ('', 'no json', '[]', '{"cwd": 3}', '{"cwd": "/no/such/folder"}'):
            self.assertEqual(self.gate(given), '')


if __name__ == '__main__':
    unittest.main()

"""The gate stops an agent that wants to finish before all changes were tested together."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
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
        self.env = {**os.environ, 'TMPDIR': folder.name, 'CLAUDE_CODE_SESSION_ID': 'lead'}
        self.env.pop('FORKWING_SESSION_ID', None)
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

    test = f'{sys.executable} -m unittest test_a'

    def task(self):
        return self.check('--task', '01', self.test)

    def gate(self, given=None, **more):
        given = json.dumps({'cwd': str(self.root), 'session_id': self.env.get('CLAUDE_CODE_SESSION_ID'), **more}) if given is None else given
        run = subprocess.run([sys.executable, str(CHECK), '--gate'], cwd='/', input=given, env=self.env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 2 if run.stderr else 0, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        return run.stderr

    def test_only_the_session_that_worked_gets_its_reminder(self):
        self.env['CLAUDE_CODE_SESSION_ID'] = 'one'
        self.task()
        self.assertEqual(self.gate(session_id='two'), '')
        self.assertIn('--all', self.gate(session_id='one'))
        self.write('a.py', 'def a(): return 2\n')
        self.task()
        self.assertEqual(self.check('--all'), 1)
        self.assertEqual(self.gate(session_id='two'), '')
        self.assertIn('NEW FAIL', self.gate(session_id='one'))

    def test_workers_share_only_the_leads_round(self):
        scope = hashlib.sha256(b'lead').hexdigest()[:16]
        self.env['CLAUDE_CODE_SESSION_ID'] = 'child'
        self.assertEqual(self.check('--task', '1', '--session', scope, self.test), 0)
        self.assertEqual(self.check('--all'), 2)
        self.assertEqual(self.gate(), '')
        self.env['CLAUDE_CODE_SESSION_ID'] = 'lead'
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_no_session_cannot_claim_another_round(self):
        self.env['CLAUDE_CODE_SESSION_ID'] = 'one'
        self.task()
        del self.env['CLAUDE_CODE_SESSION_ID']
        self.assertEqual(self.gate(), '')
        self.assertIn('--all', self.gate(session_id='one'))

    def test_a_round_that_nobody_tested_as_a_whole(self):
        self.assertEqual(self.gate(), '')  # work without agents is never stopped
        self.task()
        self.assertEqual(self.gate(stop_hook_active=True), '')  # the host asks a second time: no endless loop
        self.assertIn('--all', self.gate())
        self.assertEqual(self.gate(), '')  # it says each thing once
        self.task()
        self.commit()
        said = self.gate()
        self.assertIn('nobody tested all changes together', said)
        self.assertIn('--base', said)  # after a commit there is nothing left for --all
        self.write('a.py', 'def a(): return 1\n')
        self.task()
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_a_check_with_the_commands_ends_the_round_too(self):
        self.task()
        self.check('true')  # no test
        self.assertIn('nobody tested', self.gate())
        self.task()
        self.check('--alone', self.test)
        self.assertIn('nobody tested', self.gate())
        self.task()
        self.assertEqual(self.check(self.test), 0)
        self.assertEqual(self.gate(), '')

    def test_reminder_runs_from_the_event_folder(self):
        script = self.root / '.agents/skills/forkwing/scripts/check.py'
        script.parent.mkdir(parents=True)
        shutil.copyfile(CHECK, script)
        folder = self.root / 'one/two'
        folder.mkdir(parents=True)
        self.assertEqual(self.task(), 0)
        run = subprocess.run([sys.executable, script, '--gate'], cwd=self.root, env=self.env,
                             input=json.dumps(dict(cwd=str(folder), session_id='lead')), text=True, capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn(str(Path.home()), run.stderr)
        self.assertNotIn(str(self.root), run.stderr)
        command = run.stderr.split('run: ')[1].strip().removesuffix('.')
        self.assertEqual(command, 'python3 ../../.agents/skills/forkwing/scripts/check.py --all')
        result = subprocess.run(shlex.split(command), cwd=folder, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_code_that_changed_after_the_check(self):
        self.task()
        self.check('--all')
        self.write('notes.md', 'only words')
        self.commit()
        self.assertEqual(self.gate(), '')
        self.write('a.py', 'def a(): return 2\n')
        self.assertIn('Code changed after the last complete check', self.gate())
        self.assertEqual(self.gate(), '')

    def test_files_of_the_tests_are_no_change(self):
        self.write('test_a.py', TEST + 'open("report.xml", "w").write("1")\n')
        self.task()
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')
        (self.root / 'report.xml').unlink()
        self.commit()  # nothing is changed when the check starts
        self.task()
        (self.root / 'report.xml').unlink()
        self.check('--all')
        self.assertEqual(self.gate(), '')

    def test_a_project_without_a_commit(self):
        shutil.rmtree(self.root / '.git')
        self.git('init', '-q')
        self.task()
        self.check('--all')
        self.commit()
        self.assertEqual(self.gate(), '')

    def test_a_check_that_did_not_pass(self):
        self.write('a.py', 'def a(): return 2\n')
        self.task()
        self.assertEqual(self.check('--all'), 1)
        self.write('test_b.py', 'import unittest\nclass B(unittest.TestCase):\n    def test_b(self): pass\n')
        self.check(f'{sys.executable} -m unittest test_b')  # a smaller check hides nothing
        self.assertIn('did not pass (1 NEW FAIL)', self.gate())
        self.assertEqual(self.gate(), '')
        self.task()
        self.check('--all')
        self.write('a.py', 'def a(): return 1\n')
        self.assertEqual(self.check(self.test), 0)
        self.assertEqual(self.gate(), '')

    def test_a_failed_command_is_repeated_as_the_agent_ran_it(self):
        folder = self.root / '.git/forkwing' / hashlib.sha256(b'lead').hexdigest()[:16]
        folder.mkdir(parents=True)
        command = 'pytest tests/unit -s tests/home/pages'
        (folder / 'last.json').write_text(json.dumps(dict(time=time.time(), bad='1 NEW FAIL', failed=[command])))
        self.assertIn(f'Not passed since then: {command}. Repair', self.gate())

    def test_a_new_task_does_not_hide_a_failure(self):
        self.write('a.py', 'def a(): return 2\n')
        self.task()
        self.check('--all')
        self.check('--task', '02', f'{sys.executable} -c 0')
        said = self.gate()
        self.assertIn('02: tested alone', said)
        self.assertIn('did not pass (1 NEW FAIL). Not passed since then: ', said)
        self.assertIn(self.test, said)
        self.assertEqual(self.gate(), '')

    def test_a_failure_in_an_old_test_survives_a_commit(self):
        self.write('test_b.py', 'import unittest\nclass B(unittest.TestCase):\n    def test_b(self): pass\n')
        self.commit()
        self.write('a.py', 'def a(): return 2\n')
        self.check('--task', '01', f'{sys.executable} -m unittest test_b')
        self.assertEqual(self.check('--all'), 1)
        self.commit()
        self.check(f'{sys.executable} -m unittest test_b')
        self.assertIn('did not pass', self.gate())

    def test_the_host_has_another_temporary_folder(self):
        self.task()
        other = self.root.parent / 'other'
        other.mkdir()
        self.env['TMPDIR'] = str(other)  # Claude Code does this for commands in its sandbox
        self.assertIn('nobody tested', self.gate())

    def test_a_missing_command_keeps_the_whole_round_open(self):
        self.assertEqual(self.task(), 0)
        other = self.root.parent / 'other'
        other.mkdir()
        original = self.env['TMPDIR']
        self.env['TMPDIR'] = str(other)
        self.assertEqual(self.check('--task', '02', 'false'), 1)
        self.env['TMPDIR'] = original
        for attempt in range(2):
            run = subprocess.run([sys.executable, CHECK, '--serial', '--all'], cwd=self.root,
                                 env=self.env, capture_output=True, text=True)
            self.assertTrue(run.stdout.startswith('INCOMPLETE'), run.stdout)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('02', run.stdout)
            if not attempt:
                self.assertIn('02', self.gate())
        self.assertEqual(self.check('--task', '02', 'true'), 0)
        self.assertEqual(self.check('--serial', '--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_one_direct_command_cannot_close_two_tasks(self):
        self.task()
        self.check('--task', '02', 'false')
        self.check(self.test)
        self.assertIn('02', self.gate())

    def test_a_git_folder_without_access(self):
        (self.root / '.git').chmod(0o500)
        self.addCleanup((self.root / '.git').chmod, 0o700)
        self.task()
        self.assertIn('nobody tested', self.gate())
        self.task()
        (self.root / '.git').chmod(0o700)  # only the agent had no access
        self.assertIn('nobody tested', self.gate())

    def test_gate_sees_a_private_task_after_git_access_returns(self):
        git = self.root / '.git'
        git.chmod(0o500)
        self.addCleanup(git.chmod, 0o700)
        self.assertEqual(self.check('--task', 'private', 'false'), 1)
        git.chmod(0o700)
        self.task()
        self.assertIn('private', self.gate())
        self.assertEqual(self.gate(), '')
        self.assertEqual(self.check('--all'), 1)
        self.assertIn('did not pass', self.gate())
        self.check('--task', 'private', 'true')
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_all_sees_both_task_lists(self):
        git = self.root / '.git'
        git.chmod(0o500)
        self.addCleanup(git.chmod, 0o700)
        self.assertEqual(self.check('--task', 'private', 'false'), 1)
        git.chmod(0o700)
        self.task()
        self.assertEqual(self.check('--all'), 1)
        self.assertIn('did not pass', self.gate())

    def test_a_private_task_list_cannot_prove_the_whole_round_ran(self):
        (self.root / '.git').chmod(0o500)
        self.addCleanup((self.root / '.git').chmod, 0o700)
        self.assertEqual(self.task(), 0)
        run = subprocess.run([sys.executable, CHECK, '--all'], cwd=self.root, env=self.env,
                             capture_output=True, text=True)
        self.assertTrue(run.stdout.startswith('INCOMPLETE'), run.stdout)
        self.assertIn('shared task list', run.stdout)
        self.assertNotEqual(run.returncode, 0)

    def test_a_file_that_nobody_may_read(self):
        self.write('secret.bin', 's')
        (self.root / 'secret.bin').chmod(0)
        self.task()
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_files_outside_stay_outside(self):
        self.task()
        self.assertEqual(self.check('--all', '--allow', 'b.py'), 1)
        self.check(self.test)
        self.assertIn('files outside --allow', self.gate())

    def test_a_smaller_check_covers_only_what_it_tests(self):
        self.task()
        self.check('--all')
        self.write('settings.json', '{}')
        self.write('test_b.py', 'import unittest\nclass B(unittest.TestCase):\n    def test_b(self): pass\n')
        self.check(f'{sys.executable} -m unittest test_b')
        self.assertIn('Code changed', self.gate())
        self.task()
        self.check('--all')
        self.write('settings.json', '{"a": 1}')
        self.check(self.test)  # the same commands as before
        self.assertEqual(self.gate(), '')

    def test_source_that_changes_during_the_check(self):
        self.write('b.py', 'B = 1\n')
        self.commit()
        self.write('a.py', 'def a(): return 1  # newer\n')
        edit = "import pathlib; pathlib.Path('b.py').write_text('B = 2')"
        (self.root.parent / 'edit.py').write_text(edit)
        self.check('--task', '01', f'{sys.executable} ../edit.py && {self.test}')
        self.git('checkout', 'b.py')
        self.assertEqual(self.check('--all'), 3)
        reminder = self.gate()
        self.assertIn('INCOMPLETE', reminder)
        self.assertIn('Code changed', reminder)

    def test_source_that_the_tests_write_again_is_no_change(self):
        (self.root.parent / 'make.py').write_text("import pathlib; pathlib.Path('made.py').write_text('M = 1')")
        command = f'{sys.executable} ../make.py && {self.test}'
        self.check('--task', '01', command)
        self.assertEqual(self.check('--all'), 3)
        reminder = self.gate()
        self.assertIn('INCOMPLETE', reminder)
        self.assertNotIn('Code changed', reminder)
        self.check('--task', '01', '--runner', 'unittest', command)
        self.assertEqual(self.check('--all'), 0)
        self.assertEqual(self.gate(), '')

    def test_strange_input_locks_nobody_in(self):
        self.task()
        for given in ('', 'no json', '[]', '{"cwd": 3}', '{"cwd": "/no/such/folder"}'):
            self.assertEqual(self.gate(given), '')


if __name__ == '__main__':
    unittest.main()

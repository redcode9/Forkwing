"""Which model starts, decided by what each one reached in this project."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts'
sys.path.insert(0, str(SCRIPTS))
import check  # noqa: E402


class Pick(unittest.TestCase):
    def pick(self, results, *models):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            check.pick(list(models), results)
        return out.getvalue().split('Start with ')[1].split('.')[0]

    def test_a_small_model_starts_until_it_fails_here(self):
        for results, wanted in (({}, 'haiku'), ({'haiku': (9, 10)}, 'haiku'), ({'haiku': (0, 1)}, 'haiku'), ({'haiku': (1, 8)}, 'opus')):
            self.assertEqual(self.pick(results, 'haiku', 'opus'), wanted, results)
        three = ('haiku', 'sonnet', 'opus')
        self.assertEqual(self.pick({'haiku': (1, 8)}, *three), 'sonnet')
        self.assertEqual(self.pick({'haiku': (1, 8), 'sonnet': (1, 8)}, *three), 'opus')
        self.assertEqual(self.pick({}, 'opus'), 'opus')

    def test_unknown_names_go_by_their_order(self):
        self.assertEqual(self.pick({}, 'tiny-local', 'big-local'), 'tiny-local')
        self.assertEqual(self.pick({'tiny-local': (0, 9)}, 'tiny-local', 'big-local'), 'big-local')
        for wrong in ([], ['a', 'a']):
            with self.assertRaises(SystemExit):
                check.pick(wrong, {})

    def test_only_the_first_check_of_a_task_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'x.json')
            check.learn(file, 'c1', 'haiku', {'01': True, '02': False})
            check.learn(file, 'c1', 'haiku', {'02': True})  # repaired
            check.learn(file, 'c2', 'haiku', {'01': True})
            self.assertEqual(check.results(file)['models'], {'haiku': [2, 3]})
            file.write_text('{"models": 3')
            self.assertEqual(check.results(file)['models'], {})

    @unittest.skipUnless(os.name == 'posix', 'check.py needs Linux or macOS')
    def test_a_complete_check_teaches(self):
        with tempfile.TemporaryDirectory() as folder:
            root, env = Path(folder, 'project'), {**os.environ, 'TMPDIR': folder}
            root.mkdir()
            (root / 'a.txt').write_text('a')
            for words in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=x', '-c', 'user.email=x@example.com', 'commit', '-qm', 'x']):
                subprocess.run(['git', *words], cwd=root, check=True, capture_output=True)
            run = lambda *words: subprocess.run([sys.executable, str(SCRIPTS / 'check.py'), *words], cwd=root, env=env, capture_output=True, text=True)
            for task in ('01', '02', '03'):
                run('--task', task, 'true' if task != '02' else 'false')
            self.assertEqual(run('--all', '--model', 'haiku', '--missed', '03').returncode, 1)
            self.assertEqual(json.loads((root / '.git/forkwing-models.json').read_text())['models'], {'haiku': [1, 3]})
            self.assertIn('haiku: 1 of 3 tasks', run('--pick', 'haiku', 'opus').stdout)
            self.assertEqual(run('--model', 'haiku', 'true').returncode, 2)
            self.assertEqual(subprocess.run(['git', 'status', '--short'], cwd=root, capture_output=True, text=True).stdout, '')


if __name__ == '__main__':
    unittest.main()

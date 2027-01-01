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
        # Sonnet reads and repairs at its own price, not at the price of Opus.
        self.assertEqual(self.pick({}, 'haiku', 'claude-sonnet-5-6'), 'haiku')
        self.assertEqual(self.pick({'haiku': (0, 3)}, 'haiku', 'claude-sonnet-5-6'), 'claude-sonnet-5-6')

    def test_where_the_small_model_stops_paying_off(self):
        for passed, wanted in (((17, 20), 'haiku'), ((10, 20), 'haiku'), ((5, 20), 'opus'), ((2, 8), 'haiku'), ((1, 8), 'opus'), ((0, 4), 'opus')):
            with self.subTest(passed):
                self.assertEqual(self.pick({'haiku': passed}, 'haiku', 'opus'), wanted)

    def test_unknown_names_go_by_their_order(self):
        self.assertEqual(self.pick({}, 'tiny-local', 'big-local'), 'tiny-local')
        self.assertEqual(self.pick({'tiny-local': (0, 9)}, 'tiny-local', 'big-local'), 'big-local')
        for wrong in ([], ['a', 'a']):
            with self.assertRaises(SystemExit):
                check.pick(wrong, {})

    def test_broken_counts_are_no_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'x.json')
            check.learn(file, 'haiku', [True, False])
            check.learn(file, 'haiku', [True])
            self.assertEqual(check.results(file), {'haiku': [2, 3]})
            for text in ('{"haiku": 3', '[]', '{"haiku": [1]}', '{"haiku": ["1", 2]}'):
                file.write_text(text)
                self.assertEqual(check.results(file), {})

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
            counts = lambda: json.loads((root / '.git/forkwing-models.json').read_text())
            self.assertIn('only 01, 02, 03', run('--all', '--model', 'haiku', '--missed', '3').stderr)
            self.assertEqual(run('--all', '--model', 'haiku', '--missed', '03').returncode, 1)
            self.assertEqual(counts(), {'haiku': [1, 3]})
            run('--task', '02', 'true')  # repaired: only the first check of a task counts
            self.assertEqual(run('--all', '--model', 'haiku').returncode, 0)
            self.assertEqual(counts(), {'haiku': [1, 3]})
            self.assertIn('haiku: 1 of 3 tasks', run('--pick', 'haiku', 'opus').stdout)
            self.assertEqual(run('--model', 'haiku', 'true').returncode, 2)
            run('--task', '02', 'false')  # a new round without a commit in between
            run('--all', '--model', 'haiku')
            self.assertEqual(counts(), {'haiku': [1, 4]})
            subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.com', 'commit', '--allow-empty', '-qm', 'x'], cwd=root, check=True)  # that round was given up
            for expected in ([1, 5], [1, 5], [2, 6]):  # missed, repaired, a new round
                run('--task', '02', 'true')
                run('--all', '--model', 'haiku', *(['--missed', '02'] if expected == [1, 5] and counts() == {'haiku': [1, 4]} else []))
                self.assertEqual(counts(), {'haiku': expected})
            self.assertEqual(subprocess.run(['git', 'status', '--short'], cwd=root, capture_output=True, text=True).stdout, '')


if __name__ == '__main__':
    unittest.main()

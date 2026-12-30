"""First complete checks count once, even after repairs."""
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


class Counts(unittest.TestCase):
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
            for words in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=x', '-c', 'user.email=fixture', 'commit', '-qm', 'x']):
                subprocess.run(['git', *words], cwd=root, check=True, capture_output=True)
            (root / 'a.txt').write_text('b')
            fails = 'grep a a.txt'

            def run(*words):
                args = ['--serial', *words] if '--all' in words else words
                return subprocess.run([sys.executable, str(SCRIPTS / 'check.py'), *args],
                                      cwd=root, env=env, capture_output=True, text=True)

            for task in ('01', '02', '03'):
                run('--task', task, 'true' if task != '02' else fails)
            counts = lambda: json.loads((root / '.git/forkwing-models.json').read_text())
            self.assertIn('only 01, 02, 03', run('--all', '--model', 'haiku', '--missed', '3').stderr)
            self.assertEqual(run('--all', '--model', 'haiku', '--missed', '03').returncode, 1)
            self.assertEqual(counts(), {'haiku': [1, 3]})
            run('--task', '02', 'true')  # repaired: only the first check of a task counts
            self.assertEqual(run('--all', '--model', 'haiku').returncode, 0)
            self.assertEqual(counts(), {'haiku': [1, 3]})
            self.assertIn('haiku: 1 of 3 tasks', run('--pick', 'haiku', 'opus').stdout)
            self.assertEqual(run('--model', 'haiku', 'true').returncode, 2)
            run('--task', '02', fails)  # a new round without a commit in between
            run('--all', '--model', 'haiku')
            self.assertEqual(counts(), {'haiku': [1, 4]})
            subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=fixture', 'commit', '--allow-empty', '-qm', 'x'], cwd=root, check=True)  # that round was given up
            for expected in ([1, 5], [1, 5], [2, 6]):  # missed, repaired, a new round
                run('--task', '02', 'true')
                run('--all', '--model', 'haiku', *(['--missed', '02'] if expected == [1, 5] and counts() == {'haiku': [1, 4]} else []))
                self.assertEqual(counts(), {'haiku': expected})
            self.assertEqual(subprocess.run(['git', 'status', '--short'], cwd=root, capture_output=True, text=True).stdout, ' M a.txt\n')


if __name__ == '__main__':
    unittest.main()

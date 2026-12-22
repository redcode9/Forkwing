import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / 'skills/forkwing'


class SessionCommandTests(unittest.TestCase):
    """A normal project: the skill is committed and Python may write its caches."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        shutil.copytree(SKILL, self.root / '.claude/skills/forkwing', ignore=shutil.ignore_patterns('__pycache__'))
        (self.root / 'orders.py').write_text('rows = []\n')
        self.git('init', '-q')
        self.git('add', '-A')
        self.git('-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'x')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True)

    def call(self, command, **request):
        return subprocess.run([sys.executable, '.claude/skills/forkwing/scripts/forkwing.py', command], cwd=self.root,
                              input=json.dumps(request), capture_output=True, text=True, timeout=30)

    def test_a_second_session_receives_the_decisions(self):
        sent = self.call('session.export', consumer='reviewer', paths=['orders.py'],
                         decisions=['minimal-change'], checks=['tests-pending'])
        self.assertEqual(sent.returncode, 0, sent.stderr)
        packet = json.loads(sent.stdout)
        got = self.call('session.import', consumer='reviewer', record=packet['record'], digest=packet['digest'])
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(json.loads(got.stdout)['decisions'], ['minimal-change'])
        self.assertEqual(self.git('status', '--porcelain'), '')

        wrong = self.call('session.import', consumer='reviewer', record=packet['record'], digest='0' * 64)
        self.assertEqual(wrong.returncode, 2)
        (self.root / 'orders.py').write_text('rows = [1]\n')
        changed = self.call('session.import', consumer='reviewer', record=packet['record'], digest=packet['digest'])
        self.assertEqual(changed.returncode, 2)
        self.assertIn('clean', changed.stderr)


if __name__ == '__main__':
    unittest.main()

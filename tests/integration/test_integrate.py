import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.unit.test_journal import fixture


class IntegrationCommandTests(unittest.TestCase):
    def test_isolated_install_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, base, candidate = fixture(root)
            installed = root / 'installed'
            shutil.copytree('skills/forkwing/scripts', installed, ignore=shutil.ignore_patterns('__pycache__'))
            state = root / 'private'

            def run(action, *args, status=0):
                result = subprocess.run([sys.executable, '-B', installed / 'integrate.py',
                                         action, state, *args], cwd=root,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, status, result.stderr)
                return json.loads(result.stdout)

            self.assertEqual(run('prepare', repo, base, candidate)['state'], 'prepared')
            (repo / 'replace').write_text('my work')
            self.assertIn('after', run('resume', status=1)['diff'])
            self.assertEqual((repo / 'replace').read_text(), 'my work')
            (repo / 'replace').write_text('before')
            result = run('resume')
            self.assertEqual(result['commit'], candidate)
            self.assertEqual(run('resume'), result)
            self.assertEqual((Path(result['workspace']) / 'replace').read_text(), 'after')
            self.assertEqual((repo / 'replace').read_text(), 'before')

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


def suitable_node():
    node = shutil.which('node')
    if not node:
        return False
    try:
        version = subprocess.check_output([node, '--version'], text=True).strip().lstrip('v')
        return tuple(map(int, version.split('.')[:2])) >= (22, 18)
    except (ValueError, subprocess.SubprocessError):
        return False


class LabTest(unittest.TestCase):
    @unittest.skipUnless(suitable_node(), 'Node 22.18 or newer required')
    def test_lab_validates_all_fixtures(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(root / 'bench/lab.py')], cwd=tmp, check=True, timeout=60)
            report = json.loads((Path(tmp) / 'out/lab.json').read_text())
        self.assertTrue(report['synthetic'])
        self.assertEqual(len(report['results']), 8)
        self.assertTrue(all(row['base'] == 'failed' and row['reference'] == 'passed' and row['base_commit'] for row in report['results']))

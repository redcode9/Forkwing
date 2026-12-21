import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('repository', Path(__file__).parents[2] / 'skills/forkwing/scripts/core/repository.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

class RepositoryTest(unittest.TestCase):
    def test_scan_context_and_git(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'tests').mkdir()
            (root / 'tests/test_a.py').write_text('one\ntwo\n')
            (root / '.env').write_text('secret')
            (root / 'link').symlink_to('/etc/passwd')
            self.assertEqual(r.repository_map({'root': d})['tests'], ['tests/test_a.py'])
            self.assertEqual(r.context({'root': d, 'path': 'tests/test_a.py', 'start': 2})['lines'], ['two'])
            with self.assertRaises(ValueError): r.context({'root': d, 'path': 'link'})
            subprocess.run(['git', 'init', '-q', d], check=True)
            self.assertTrue(r.changes({'root': d})['changes'])
            self.assertEqual(r.diff({'root': d, 'path': 'tests/test_a.py'})['diff'], '')

    def test_paths_and_actual_diff(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            subprocess.run(['git', 'init', '-q', d], check=True)
            subprocess.run(['git', '-C', d, 'config', 'user.email', 'test@example.com'], check=True)
            subprocess.run(['git', '-C', d, 'config', 'user.name', 'Test'], check=True)
            (root / 'file.txt').write_text('before\n')
            (root / 'other.txt').write_text('other\n')
            subprocess.run(['git', '-C', d, 'add', '.'], check=True)
            subprocess.run(['git', '-C', d, 'commit', '-qm', 'initial'], check=True)
            (root / 'file.txt').write_text('after\n')
            self.assertIn('+after', r.diff({'root': d, 'path': 'file.txt'})['diff'])
            for path in ('../outside', '/etc/passwd', 'C:/secret', '.git/config', '.ssh/key', ':(glob)*', 'dir/../file.txt'):
                with self.subTest(path=path), self.assertRaises((ValueError, FileNotFoundError)):
                    r.context({'root': d, 'path': path})
            (root / 'binary').write_bytes(b'abc\0secret')
            for command in (r.context, r.diff):
                with self.assertRaises(ValueError):
                    command({'root': d, 'path': 'binary'})
            (root / 'alias').symlink_to(root / 'file.txt')
            with self.assertRaises(ValueError):
                r.diff({'root': d, 'path': 'alias'})
            self.assertEqual(r.diff({'root': d, 'path': 'other.txt'})['diff'], '')

if __name__ == '__main__': unittest.main()

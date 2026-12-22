import concurrent.futures
import os
from unittest.mock import patch
import subprocess
import tempfile
import unittest
from pathlib import Path

from skills.forkwing.scripts.recovery.workspaces import create_workspace, reserve


class WorkspaceTests(unittest.TestCase):
    def test_pinned_base_and_allowed_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); repo = root / 'repo'; repo.mkdir()
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.email', 'test@example.com'], check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.name', 'Test'], check=True)
            (repo / 'a').write_text('base'); (repo / 'b').write_text('base')
            subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(repo), 'commit', '-qm', 'base'], check=True)
            commit = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
            (repo / 'a').write_text('edit'); (repo / 'b').write_text('other')
            create_workspace(repo, root / 'copy', commit, ['a'])
            self.assertEqual((root / 'copy/a').read_text(), 'edit')
            self.assertEqual((root / 'copy/b').read_text(), 'base')
            with self.assertRaises(ValueError):
                create_workspace(repo, root / 'bad', commit, ['../outside'])

    def test_racing_reservations(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'locks.db'
            def attempt(owner):
                return reserve(db, owner, ['src/file'], ['gpu'])
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(attempt, ['one', 'two'])), [False, True])
            self.assertFalse(reserve(db, 'three', ['src'], []))
            self.assertFalse(reserve(db, 'four', [], ['gpu']))

    def test_aliases_and_atomic_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'locks'
            self.assertTrue(reserve(db, 'one', ['Src/File'], ['gpu']))
            self.assertFalse(reserve(db, 'two', ['src/file', 'free'], []))
            self.assertTrue(reserve(db, 'three', ['free'], []))
            with self.assertRaises(ValueError):
                reserve(db, 'bad', ['.Git/config'], [])

    def test_object_formats_and_overlay_guards(self):
        for fmt in ('sha1', 'sha256'):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); repo = root / 'repo'; repo.mkdir()
                subprocess.run(['git', 'init', '-q', '--object-format=' + fmt, str(repo)], check=True)
                subprocess.run(['git', '-C', str(repo), 'config', 'user.email', 'test@example.com'], check=True)
                subprocess.run(['git', '-C', str(repo), 'config', 'user.name', 'Test'], check=True)
                (repo / 'run').write_text('base')
                subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
                subprocess.run(['git', '-C', str(repo), 'commit', '-qm', 'base'], check=True)
                commit = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
                (repo / 'run').write_text('edit'); (repo / 'run').chmod(0o755)
                with patch.dict(os.environ, {'GIT_DIR': str(root / 'missing'), 'GIT_WORK_TREE': str(root)}):
                    create_workspace(repo, root / 'copy', commit, ['run'])
                self.assertTrue((root / 'copy/run').stat().st_mode & 0o111)
                for name in ('.Git/config', '.env', 'id_rsa'):
                    with self.assertRaises(ValueError):
                        create_workspace(repo, root / 'bad', commit, [name])
                with self.assertRaises(ValueError):
                    create_workspace(repo, repo / 'nested', commit)

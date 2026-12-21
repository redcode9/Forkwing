import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, 'skills/forkwing/scripts')
from core.coordinator import Run


class RecoveryTests(unittest.TestCase):
    def test_partial_integration_is_blocked_without_rollback(self):
        state = json.loads(Path('tests/fixtures/state.json').read_text())
        result = json.loads(Path('tests/fixtures/result.json').read_text())
        with tempfile.TemporaryDirectory() as root:
            run = Run(state, root)
            self.addCleanup(shutil.rmtree, run.log.parent)
            run.start('api', 'worker', result['base'])
            run.submit(result, 'worker', {p: 'new' for p in result['changed']})
            import core.coordinator as coordinator
            original = coordinator.os.link
            calls = 0
            def fail_second(*args):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError('injected failure')
                return original(*args)
            with patch.object(coordinator.os, 'link', side_effect=fail_second):
                with self.assertRaises(OSError):
                    run.integrate('api')
            self.assertEqual(state['states']['api'], 'blocked')
            self.assertEqual((Path(root) / result['changed'][0]).read_text(), 'new')
            self.assertFalse((Path(root) / result['changed'][1]).exists())
            self.assertNotIn('api', state.get('integrated', []))

    def test_existing_mode_and_concurrent_edit(self):
        state = json.loads(Path('tests/fixtures/state.json').read_text())
        result = json.loads(Path('tests/fixtures/result.json').read_text())
        with tempfile.TemporaryDirectory() as root:
            paths = [Path(root) / p for p in result['changed']]
            paths[0].parent.mkdir()
            for path in paths:
                path.write_text('old')
                path.chmod(0o640)
            run = Run(state, root)
            self.addCleanup(shutil.rmtree, run.log.parent)
            run.start('api', 'worker', result['base'])
            run.submit(result, 'worker', {p: 'new' for p in result['changed']})
            import core.coordinator as coordinator
            original = coordinator.os.replace
            def edit_after_first(src, dst):
                original(src, dst)
                paths[1].write_text('user edit')
            with patch.object(coordinator.os, 'replace', side_effect=edit_after_first):
                with self.assertRaises(ValueError):
                    run.integrate('api')
            self.assertEqual(paths[1].read_text(), 'user edit')
            self.assertEqual(paths[0].stat().st_mode & 0o777, 0o640)
            self.assertEqual(state['states']['api'], 'blocked')

    def test_snapshot_linked_worktree_and_large_tree(self):
        import subprocess
        from core.coordinator import snapshot
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            root.mkdir()
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            subprocess.run(['git', '-C', str(root), '-c', 'user.name=Test', '-c',
                            'user.email=test@example.com', 'commit', '--allow-empty',
                            '-qm', 'init'], check=True)
            worktree = Path(tmp) / 'linked'
            subprocess.run(['git', '-C', str(root), 'worktree', 'add', '-qb',
                            'linked-test', str(worktree)], check=True)
            for i in range(1000):
                (worktree / f'f{i}').write_text(str(i))
            from core.repository import changes
            result = changes({"root": str(worktree)})
            self.assertTrue(result["truncated"])
            self.assertEqual(len(result["changes"]), 500)
            snap = snapshot(worktree)
            self.assertEqual(len(snap), 1000)
            self.assertNotIn('.git', snap)

    def test_deletion_and_rename_values_are_rejected(self):
        state = json.loads(Path('tests/fixtures/state.json').read_text())
        result = json.loads(Path('tests/fixtures/result.json').read_text())
        with tempfile.TemporaryDirectory() as root:
            run = Run(state, root)
            self.addCleanup(shutil.rmtree, run.log.parent)
            run.start('api', 'worker', result['base'])
            paths = result['changed']
            for value in (None, {'rename': paths[1]}):
                with self.assertRaises(ValueError):
                    run.submit(result, 'worker', {paths[0]: value, paths[1]: 'x'})

    def test_interrupted_staging_cleanup_blocks_retry(self):
        state = json.loads(Path('tests/fixtures/state.json').read_text())
        result = json.loads(Path('tests/fixtures/result.json').read_text())
        with tempfile.TemporaryDirectory() as root:
            run = Run(state, root)
            self.addCleanup(shutil.rmtree, run.log.parent)
            run.start('api', 'worker', result['base'])
            run.submit(result, 'worker', {p: 'new' for p in result['changed']})
            unlink = Path.unlink

            def interrupt(path, **kwargs):
                if path.name.startswith('.forkwing-') and not kwargs:
                    raise OSError('cleanup interrupted')
                return unlink(path, **kwargs)

            with patch.object(Path, 'unlink', interrupt), self.assertRaises(OSError):
                run.integrate('api')
            self.assertEqual(state['states']['api'], 'blocked')
            self.assertEqual((Path(root) / result['changed'][0]).read_text(), 'new')
            self.assertFalse(list(Path(root).rglob('.forkwing-*')))

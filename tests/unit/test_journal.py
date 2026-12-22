import concurrent.futures
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from skills.forkwing.scripts.recovery.journal import Conflict, head, initialize, prepare, recover, workspace


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def fixture(root):
    repo = root / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    git(repo, 'config', 'user.name', 'Test')
    git(repo, 'config', 'user.email', 'test@example.com')
    for name in ('old', 'remove', 'replace'):
        (repo / name).write_text('before')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'base')
    base = git(repo, 'rev-parse', 'HEAD')
    git(repo, 'mv', 'old', 'renamed')
    (repo / 'remove').unlink()
    (repo / 'replace').write_text('after')
    (repo / 'new').write_text('new')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'candidate')
    candidate = git(repo, 'rev-parse', 'HEAD')
    git(repo, 'switch', '-q', '--detach', base)
    return repo, base, candidate


def fingerprint(root):
    data = b''.join(p.name.encode() + b'\0' + p.read_bytes() + b'\0'
                    for p in sorted(root.iterdir()) if p.is_file())
    return hashlib.sha256(data).hexdigest()


class JournalTests(unittest.TestCase):
    def test_conflicts_and_concurrent_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, base, candidate = fixture(root)
            db = root / 'journal'
            initialize(db, repo, base)
            prepare(db, 'one', base, candidate)
            prepare(db, 'two', base, candidate)
            (repo / 'replace').write_text('user edit')
            with self.assertRaises(Conflict) as error: recover(db, 'one')
            self.assertIn('after', error.exception.diff)
            (repo / 'replace').write_text('before')
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(list(pool.map(lambda _: recover(db, 'one'), range(2))), ['applied', 'applied'])
            with self.assertRaises(Conflict): recover(db, 'two')
            self.assertEqual(head(db), candidate)
            self.assertEqual((repo / 'replace').read_text(), 'before')
            self.assertEqual(git(repo, 'rev-parse', 'HEAD'), base)
            self.assertEqual(fingerprint(repo), '2dbdbc0b12806aca3f28598839d7b9c02cbddde9dd401482b72bc6720e1d6471')
            self.assertEqual(fingerprint(workspace(db)), 'f05c5380c180f07c0132b2176dd3f8d806598969514e75257d43a2ebe8114876')

    def test_process_crashes_before_and_after_transaction_commit(self):
        for boundary in ('before', 'after'):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                repo, base, candidate = fixture(root)
                db = root / 'journal'
                initialize(db, repo, base)
                prepare(db, 'one', base, candidate)
                script = '''import os, sys
from contextlib import contextmanager
import skills.forkwing.scripts.recovery.journal as j
original = j.transaction
@contextmanager
def crash(path):
    with original(path) as db:
        yield db
        if sys.argv[2] == 'before': os._exit(73)
    if sys.argv[2] == 'after': os._exit(73)
j.transaction = crash
j.recover(sys.argv[1], 'one')
'''
                self.assertEqual(subprocess.run([sys.executable, '-c', script, str(db), boundary]).returncode, 73)
                self.assertEqual(head(db), base if boundary == 'before' else candidate)
                if boundary == 'after': (repo / 'replace').write_text('user edit')
                before = hashlib.sha256((repo / 'replace').read_bytes()).hexdigest()
                self.assertEqual(recover(db, 'one'), 'applied')
                self.assertEqual(hashlib.sha256((repo / 'replace').read_bytes()).hexdigest(), before)
                self.assertEqual(head(db), candidate)

    def test_existing_edit_blocks_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, base, candidate = fixture(root)
            db = root / 'journal'
            initialize(db, repo, base)
            (repo / 'new').write_text('my draft')
            with self.assertRaises(Conflict) as error:
                prepare(db, 'one', base, candidate)
            self.assertIn('new', error.exception.diff)
            self.assertEqual((repo / 'new').read_text(), 'my draft')

    def test_interrupt_each_private_step(self):
        for action in 'AMRD':
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                repo, base, candidate = fixture(root)
                db = root / 'journal'
                initialize(db, repo, base)
                prepare(db, 'one', base, candidate)
                script = '''import os, sys
import skills.forkwing.scripts.recovery.journal as j
original = j._step
def crash(repo, candidate, action, paths):
    original(repo, candidate, action, paths)
    if action == sys.argv[2]:
        os._exit(73)
j._step = crash
j.recover(sys.argv[1], 'one')
'''
                result = subprocess.run([sys.executable, '-c', script, str(db), action])
                self.assertEqual(result.returncode, 73)
                self.assertEqual(head(db), base)
                (repo / 'replace').write_text('later edit')
                with self.assertRaises(Conflict) as error:
                    recover(db, 'one')
                self.assertIn('after', error.exception.diff)
                self.assertEqual((repo / 'replace').read_text(), 'later edit')
                (repo / 'replace').write_text('before')
                with self.assertRaises(Conflict) as error:
                    recover(db, 'one')
                self.assertIn('after', error.exception.diff)
                self.assertEqual(head(db), base)
                self.assertEqual(workspace(db), repo.resolve())

    def test_unrelated_user_state_prevents_switch(self):
        from unittest.mock import patch
        from skills.forkwing.scripts.recovery import journal
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, base, candidate = fixture(root)
            db = root / 'journal'
            initialize(db, repo, base)
            draft = repo / 'draft'
            draft.write_text('private')
            with self.assertRaises(Conflict):
                prepare(db, 'one', base, candidate)
            draft.unlink()
            prepare(db, 'one', base, candidate)
            original = journal._materialize

            def concurrent_edit(*args):
                original(*args)
                draft.write_text('later')

            with patch.object(journal, '_materialize', concurrent_edit):
                with self.assertRaises(Conflict):
                    recover(db, 'one')
            self.assertEqual(journal.workspace(db), repo.resolve())
            self.assertEqual(draft.read_text(), 'later')

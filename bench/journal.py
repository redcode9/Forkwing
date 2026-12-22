"""Journal immutable candidate commits against a private SQLite integration head."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from bench.broker import transaction
from bench.workspaces import _path, create_workspace
from uuid import uuid4


class Conflict(RuntimeError):
    def __init__(self, reason, diff):
        super().__init__(reason)
        self.diff = diff


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.check_output(['git', '-C', str(repo), *args], env=env)


def _commit(repo, commit):
    if not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit):
        raise ValueError('full object ID required')
    if _git(repo, 'rev-parse', '--verify', commit + '^{commit}').decode().strip() != commit:
        raise ValueError('expected commit')


def _snapshot(repo, names):
    result = {}
    for name in names:
        path = Path(repo)
        for part in name.split('/'):
            path /= part
            if path.is_symlink():
                raise ValueError('symlink in affected path')
        try:
            mode = path.stat().st_mode
            if not stat.S_ISREG(mode):
                raise ValueError('affected path is not a regular file')
            result[name] = [stat.S_IMODE(mode), hashlib.sha256(path.read_bytes()).hexdigest()]
        except FileNotFoundError:
            result[name] = None
    return result


def initialize(database, repository, base):
    repo = str(Path(repository).resolve())
    _commit(repo, base)
    with transaction(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS head (repo TEXT, commit_id TEXT, workspace TEXT)')
        db.execute('''CREATE TABLE IF NOT EXISTS journal (
            id TEXT PRIMARY KEY, base TEXT, candidate TEXT, snapshot TEXT,
            steps TEXT, destination TEXT, state TEXT)''')
        if db.execute('SELECT 1 FROM head').fetchone():
            raise ValueError('head already initialized')
        db.execute('INSERT INTO head VALUES (?, ?, ?)', (repo, base, repo))


def _diff(repo, base, candidate, *options):
    return _git(repo, 'diff', '--no-ext-diff', '--no-textconv', *options, base, candidate, '--')


def _steps(repo, base, candidate):
    fields = iter(_diff(repo, base, candidate, '-M', '--name-status', '-z').split(b'\0'))
    for status in fields:
        if not status:
            break
        action = chr(status[0])
        if action not in 'AMRD':
            raise ValueError('unsupported file operation')
        yield action, [_path(os.fsdecode(next(fields))) for _ in range(2 if action == 'R' else 1)]


def _clean(source, commit):
    flags = _git(source, 'ls-files', '-v', '-z').split(b'\0')
    return (_git(source, 'rev-parse', 'HEAD').decode().strip() == commit
            and all(name.startswith(b'H ') for name in flags if name)
            and not _git(source, '-c', 'core.filemode=true', 'status', '--porcelain',
                         '--ignore-submodules=none', '--ignored', '-uall'))


def _check_base(repo, source, base, paths, diff):
    # Compare bytes even for ignored files and assume-unchanged index entries.
    snapshot = _snapshot(source, paths)
    for name in paths:
        entry = _git(repo, '--literal-pathspecs', 'ls-tree', '-z', base, '--', name)
        actual = snapshot[name]
        if not entry and actual is None:
            continue
        if entry and actual:
            mode, kind, oid = entry.partition(b'\t')[0].split()
            if kind == b'blob' and mode in (b'100644', b'100755'):
                digest = hashlib.sha256(_git(repo, 'cat-file', 'blob', oid)).hexdigest()
                if digest == actual[1] and bool(actual[0] & 0o100) == (mode == b'100755'):
                    continue
        raise Conflict('affected path differs from base', diff)
    return snapshot


def prepare(database, operation, base, candidate):
    if not isinstance(operation, str) or not operation:
        raise ValueError('operation ID required')
    with transaction(database) as db:
        repo, current, source = db.execute('SELECT * FROM head').fetchone()
        for commit in (base, candidate):
            _commit(repo, commit)
        steps = list(_steps(repo, base, candidate))
        if not steps:
            raise ValueError('empty change')
        diff = _diff(repo, base, candidate).decode(errors='replace')
        if current != base or not _clean(source, base):
            raise Conflict('integration head or workspace changed', diff)
        entries = _git(repo, 'ls-tree', '-rz', candidate).split(b'\0')
        if any(not entry.startswith((b'100644 ', b'100755 ')) for entry in entries if entry):
            raise Conflict('only regular files supported', diff)
        paths = [name for _, names in steps for name in names]
        snapshot = _check_base(repo, source, base, paths, diff)
        destination = Path(database).resolve().parent / ('integration-' + uuid4().hex)
        db.execute('INSERT INTO journal VALUES (?, ?, ?, ?, ?, ?, ?)',
                   (operation, base, candidate, json.dumps(snapshot), json.dumps(steps),
                    str(destination), 'prepared'))


def recover(database, operation):
    with transaction(database) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='checkpoints'").fetchone():
            if db.execute('SELECT 1 FROM checkpoints WHERE operation=?', (operation,)).fetchone():
                raise PermissionError('use checkpoint acceptance')
        return _apply(db, operation)


def _step(repo, candidate, action, paths):
    _git(repo, '--literal-pathspecs', 'restore', '--source=' + candidate,
         '--staged', '--worktree', '--', *paths)


def _materialize(repo, dest, base, candidate, steps):
    if dest.is_symlink():
        raise ValueError('invalid workspace')
    if not dest.exists():
        create_workspace(repo, dest, base)
        _git(dest, 'fetch', '--quiet', '--no-tags', repo, candidate)
        for action, paths in steps:
            _step(dest, candidate, action, paths)
        _git(dest, 'update-ref', 'HEAD', candidate, base)
    # Never resume writes into a directory left by a previous process.
    if not (dest / '.git').is_dir() or (dest / '.git').is_symlink():
        raise ValueError('incomplete workspace')
    if (not _clean(dest, candidate)
            or _git(dest, 'write-tree') != _git(repo, 'rev-parse', candidate + '^{tree}')):
        raise ValueError('workspace differs from candidate')


def _apply(db, operation):
    repo, current, source = db.execute('SELECT * FROM head').fetchone()
    row = db.execute('SELECT * FROM journal WHERE id = ?', (operation,)).fetchone()
    if row is None:
        raise ValueError('unknown operation')
    _, base, candidate, snapshot, steps, destination, state = row
    if state == 'applied':
        return state
    diff = _diff(repo, base, candidate).decode(errors='replace')
    if current != base or not _clean(source, base):
        raise Conflict('integration head or workspace changed', diff)
    expected = json.loads(snapshot)
    try:
        if _snapshot(source, expected) != expected:
            raise Conflict('affected working path changed', diff)
        _materialize(repo, Path(destination), base, candidate, json.loads(steps))
        if not _clean(source, base) or _snapshot(source, expected) != expected:
            raise Conflict('source changed during integration', diff)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise Conflict('inspect interrupted workspace', diff) from error
    db.execute('UPDATE head SET commit_id = ?, workspace = ?', (candidate, destination))
    db.execute("UPDATE journal SET state = 'applied' WHERE id = ?", (operation,))
    return 'applied'


def head(database):
    with transaction(database) as db:
        return db.execute('SELECT commit_id FROM head').fetchone()[0]


def workspace(database):
    with transaction(database) as db:
        return Path(db.execute('SELECT workspace FROM head').fetchone()[0])

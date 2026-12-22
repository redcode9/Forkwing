"""Disposable Git checkouts and cooperative, durable reservations."""
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import unicodedata

from bench.broker import transaction


def _path(value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError('expected a relative path')
    p = PurePosixPath(value)
    if p.is_absolute() or any(part in ('..', '.') for part in value.split('/')) or str(p) != value or any(part.casefold() == '.git' for part in p.parts):
        raise ValueError('unsafe path')
    return value


def create_workspace(repository, destination, commit, edits=()):
    """Clone an exact commit and overlay explicitly named regular files."""
    if not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit):
        raise ValueError('commit must be a full Git object ID')
    paths = [_path(p) for p in edits]
    if Path(destination).is_symlink():
        raise ValueError('symlink destination')
    repo, dest = Path(repository).resolve(), Path(destination).resolve()
    if dest == repo or repo in dest.parents:
        raise ValueError('destination inside source')
    for name in paths:
        for part in name.casefold().split('/'):
            if part == '.env' or part.startswith('.env.') or part in ('id_rsa', 'id_ed25519', '.netrc', '.npmrc', '.pypirc', 'credentials') or part.endswith(('.pem', '.key', '.p12', '.pfx')):
                raise ValueError('credential-like overlay')
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0')
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    # Reject symlinks in every source component; never follow an edit outside repo.
    for name in paths:
        current = repo
        for part in name.split('/'):
            current = current / part
            if current.is_symlink():
                raise ValueError('symlink edit')
        if not current.is_file():
            raise ValueError('edit must be a regular file')
    dest.mkdir()
    try:
        subprocess.run(['git', 'clone', '--quiet', '--no-local', '--no-checkout', '--', str(repo), str(dest)], check=True, env=env)
        subprocess.run(['git', '-C', str(dest), 'checkout', '--quiet', '--detach', commit], check=True, env=env)
        actual = subprocess.check_output(['git', '-C', str(dest), 'rev-parse', 'HEAD'], text=True, env=env).strip()
        if actual != commit:
            raise ValueError('commit mismatch')
        for name in paths:
            target = dest / name
            for parent in (target, *target.parents):
                if parent == dest:
                    break
                if parent.is_symlink():
                    raise ValueError('symlink in destination')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / name, target)
            os.chmod(target, (target.stat().st_mode & ~0o111) | ((repo / name).stat().st_mode & 0o111))
    except BaseException:
        shutil.rmtree(dest)
        raise


def _check_owner(db, owner):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='checkpoints'").fetchone():
        if db.execute("SELECT 1 FROM checkpoints WHERE owner=?", (owner,)).fetchone():
            raise PermissionError('owner reserved for checkpoint cleanup')


def reserve(database, owner, paths=(), resources=()):
    """Atomically reserve all names or none; reservations persist until released."""
    if not isinstance(owner, str) or not owner:
        raise ValueError('owner required')
    paths = [_path(p) for p in paths]
    resources = sorted(set(resources))
    if any(not isinstance(r, str) or not r for r in resources):
        raise ValueError('invalid resource')
    paths = sorted(set(unicodedata.normalize('NFC', p).casefold() for p in paths))
    with transaction(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS reservations (kind TEXT, name TEXT, owner TEXT, PRIMARY KEY(kind, name))')
        _check_owner(db, owner)
        rows = db.execute('SELECT kind, name FROM reservations').fetchall()
        for kind, name in rows:
            if kind == 'resource' and name in resources:
                return False
            if kind == 'path' and any(name == p or name.startswith(p + '/')
                                      or p.startswith(name + '/') for p in paths):
                return False
        db.executemany('INSERT INTO reservations VALUES (?, ?, ?)', [('path', p, owner) for p in paths] + [('resource', r, owner) for r in resources])
        return True


def release(database, owner):
    if not isinstance(owner, str) or not owner:
        raise ValueError('owner required')
    with transaction(database) as db:
        _check_owner(db, owner)
        db.execute('DELETE FROM reservations WHERE owner = ?', (owner,))

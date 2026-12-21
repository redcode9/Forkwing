"""Bounded, local-only repository inspection helpers."""
import os
import subprocess
import threading
import ntpath
from pathlib import Path

MAX_FILES = 500
MAX_BYTES = 65536
SKIP = {'.git', 'node_modules', 'vendor', '__pycache__', '.venv', 'venv'}


def _root(args):
    p = Path(args.get('root', '.')).resolve(strict=True)
    if not p.is_dir():
        raise ValueError('root must be a directory')
    return p


def _safe(root, name):
    if not isinstance(name, str) or not name or ntpath.splitdrive(name)[0] or name.startswith(('/', '\\')) or '\\' in name:
        raise ValueError('path must be relative')
    parts = name.split('/')
    if any(part in ('', '.', '..') or part.startswith('.') for part in parts):
        raise ValueError('hidden or traversal paths are unavailable')
    p = root
    for part in parts:
        p = p / part
        if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
            raise ValueError('links are not allowed')
    p = p.resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file() or _secret(p.name):
        raise ValueError('path is outside scope or unavailable')
    return p


def _text(data):
    if b'\0' in data:
        raise ValueError('binary files are unavailable')
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError('binary or non-UTF-8 files are unavailable') from exc


def _secret(name):
    n = name.lower()
    return n.startswith('.env') or n in {'id_rsa', 'id_ed25519', '.netrc'} or n.endswith(('.pem', '.key', '.p12', '.pfx'))


def scan(args):
    root = _root(args)
    limit = min(MAX_FILES, max(1, int(args.get('limit', 200))))
    files = []
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (Path(base) / d).is_symlink() and not getattr(Path(base) / d, 'is_junction', lambda: False)())
        for name in sorted(names):
            p = Path(base) / name
            if not p.is_symlink() and not _secret(name):
                files.append(p.relative_to(root).as_posix())
                if len(files) > limit:
                    return {'files': files[:limit], 'truncated': True}
    return {'files': files, 'truncated': False}


def repository_map(args):
    result = scan(args)
    result['tests'] = [p for p in result['files'] if any(part in ('test', 'tests', '__tests__') for part in p.split('/')) or Path(p).name.startswith('test_') or '.test.' in p or '.spec.' in p]
    return result


def context(args):
    root = _root(args)
    p = _safe(root, args['path'])
    start = max(1, int(args.get('start', 1)))
    count = min(200, max(1, int(args.get('lines', 80))))
    with p.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    lines = _text(data[:MAX_BYTES]).splitlines()
    return {'path': p.relative_to(root).as_posix(), 'start': start, 'lines': lines[start-1:start-1+count], 'truncated': len(data) > MAX_BYTES or start - 1 + count < len(lines)}


def _git(args, command):
    root = _root(args)
    marker = root / '.git'
    if not marker.is_dir() or marker.is_symlink():
        raise ValueError('root must be a Git repository root with local metadata')
    env = {'PATH': os.defpath, 'HOME': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_TERMINAL_PROMPT': '0',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_LITERAL_PATHSPECS': '1', 'LC_ALL': 'C'}
    proc = subprocess.Popen(['git', '-C', str(root), '-c', 'core.quotepath=false',
                             '-c', 'core.fsmonitor=false', *command],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
    expired = threading.Event()
    def timeout():
        expired.set()
        proc.kill()
    timer = threading.Timer(10, timeout)
    timer.start()
    try:
        data = proc.stdout.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            proc.kill()
        code = proc.wait()
        if expired.is_set():
            raise ValueError('git command timed out')
        if code and len(data) <= MAX_BYTES:
            raise ValueError('git command failed')
        return data
    finally:
        timer.cancel()
        proc.stdout.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def changes(args):
    data = _git(args, ['status', '--porcelain=v1', '-z', '--untracked-files=normal'])
    truncated = len(data) > MAX_BYTES
    if truncated:
        data = data[:MAX_BYTES].rsplit(b'\0', 1)[0] + b'\0' if b'\0' in data[:MAX_BYTES] else b''
    entries = data.split(b'\0')
    items = []
    i = 0
    while i < len(entries) and entries[i]:
        entry = entries[i].decode('utf-8', 'replace'); i += 1
        status, path = entry[:2], entry[3:]
        if 'R' in status or 'C' in status:
            if i >= len(entries) or not entries[i]:
                break
            i += 1
        if not _secret(Path(path).name) and not any(part.startswith('.') for part in path.split('/')):
            items.append({'status': status, 'path': path})
    return {'changes': items[:MAX_FILES], 'truncated': len(items) > MAX_FILES or truncated}


def diff(args):
    root = _root(args)
    path = args.get('path')
    if not path:
        raise ValueError('path is required')
    p = _safe(root, path)
    with p.open('rb') as f:
        _text(f.read(MAX_BYTES))
    data = _git(args, ['--no-pager', 'diff', '--no-ext-diff', '--no-textconv', '--no-color', '--', path])
    return {'diff': data[:MAX_BYTES].decode('utf-8', 'replace'), 'truncated': len(data) > MAX_BYTES}


COMMANDS = {'repository.scan': scan, 'repository.map': repository_map, 'repository.context': context, 'repository.changes': changes, 'repository.diff': diff}

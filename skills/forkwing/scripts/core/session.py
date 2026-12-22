"""Opt-in, revision-bound session evidence with a separately trusted digest."""
import hashlib
import hmac
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

DECISIONS = frozenset(('minimal-change', 'preserve-compatibility', 'defer-change'))
CHECKS = frozenset(('tests-pending', 'review-pending', 'integration-pending'))


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.check_output(['git', '-C', str(repo), *args], env=env, stderr=subprocess.DEVNULL)


def _clean(repo, revision):
    if not isinstance(revision, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', revision):
        raise ValueError('full revision required')
    if _git(repo, 'rev-parse', '--show-toplevel').decode().strip() != str(repo) or _git(repo, 'rev-parse', 'HEAD').decode().strip() != revision:
        raise ValueError('repository or revision mismatch')
    if _git(repo, 'status', '--porcelain=v1', '-z', '--untracked-files=all'):
        raise ValueError('repository must be clean')


def _consumer(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', value):
        raise ValueError('invalid consumer')


def _codes(values, allowed):
    if not isinstance(values, list) or any(not isinstance(x, str) or x not in allowed for x in values) or len(values) != len(set(values)):
        raise ValueError('invalid evidence codes')
    return sorted(values)


def _files(repo, paths):
    if not isinstance(paths, list) or len(paths) > 100 or any(not isinstance(p, str) for p in paths) or len(set(paths)) != len(paths):
        raise ValueError('invalid paths')
    result = []
    for name in sorted(paths):
        p = PurePosixPath(name)
        if not name or not name.isprintable() or '\\' in name or p.is_absolute() or str(p) != name or any(part in ('', '.', '..') or part.casefold() == '.git' for part in name.split('/')):
            raise ValueError('unsafe path')
        current = repo
        for part in p.parts:
            current /= part
            if current.is_symlink():
                raise ValueError('symlink path')
        tracked = _git(repo, 'ls-files', '-z', '--', ':(literal)' + name).split(b'\0')
        if os.fsencode(name) not in tracked or not current.is_file():
            raise ValueError('path must be tracked regular file')
        result.append({'path': name, 'sha256': hashlib.sha256(current.read_bytes()).hexdigest()})
    return result


def _encode(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def export_session(repository, revision, consumer, paths, decisions, checks):
    repo = Path(repository).resolve()
    _consumer(consumer)
    _clean(repo, revision)
    record = {'version': 1, 'revision': revision, 'consumer': consumer,
              'files': _files(repo, paths), 'decisions': _codes(decisions, DECISIONS), 'checks': _codes(checks, CHECKS)}
    _clean(repo, revision)
    data = _encode(record)
    if len(data) > 65536:
        raise ValueError('record too large')
    return data, hashlib.sha256(data).hexdigest()


def import_session(repository, data, trusted_digest, consumer):
    _consumer(consumer)
    if not isinstance(data, bytes) or len(data) > 65536 or not isinstance(trusted_digest, str) or not re.fullmatch(r'[0-9a-f]{64}', trusted_digest) or not hmac.compare_digest(hashlib.sha256(data).hexdigest(), trusted_digest):
        raise ValueError('digest mismatch')
    try:
        record = json.loads(data)
        if not isinstance(record, dict) or set(record) != {'version', 'revision', 'consumer', 'files', 'decisions', 'checks'} or type(record['version']) is not int or record['version'] != 1 or record['consumer'] != consumer or _encode(record) != data:
            raise ValueError('invalid record')
        if not isinstance(record['files'], list) or any(not isinstance(f, dict) or set(f) != {'path', 'sha256'} for f in record['files']):
            raise ValueError('invalid files')
        if _codes(record['decisions'], DECISIONS) != record['decisions'] or _codes(record['checks'], CHECKS) != record['checks']:
            raise ValueError('noncanonical evidence')
        repo = Path(repository).resolve()
        _clean(repo, record['revision'])
        if _files(repo, [f['path'] for f in record['files']]) != record['files']:
            raise ValueError('file mismatch')
        _clean(repo, record['revision'])
        return record
    except (KeyError, TypeError, UnicodeError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise ValueError('invalid session') from exc

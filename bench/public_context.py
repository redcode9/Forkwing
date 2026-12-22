"""Opt-in real release pairs. Read Git blobs only; never execute repository code."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

if __package__:
    from .incremental import exchange, reusable_hashes
else:
    from incremental import exchange, reusable_hashes
from core.repository import MAX_BYTES

PAIRS = {
    'flask': ('ab8149664182b662453a563161aa89013c806dc9', '7fff56f5172c48b6f3aedf17ee14ef5c2533dfd1'),
    'click': ('219206a18666624072fdbb803901e5eb7ce575a1', 'fd183b2ced1cb5857784fe7fb22f4982f671f098'),
}


def compare_files(previous, current):
    paths = sorted(current)
    excluded = [p for p in paths if max(len(previous.get(p, b'')), len(current[p])) > MAX_BYTES]
    totals = dict(cold=0, full=0, all_hashes=0, selective=0)
    with tempfile.TemporaryDirectory() as tmp:
        for path in paths:
            if path in excluded:
                continue
            request = dict(paths=[path])
            target = Path(tmp, path)
            if not target.resolve().is_relative_to(Path(tmp).resolve()):
                raise ValueError('invalid Git path')
            target.parent.mkdir(parents=True, exist_ok=True)
            prior = []
            if path in previous:
                target.write_bytes(previous[path])
                prior, size = exchange(tmp, request)
                totals['cold'] += size
            target.write_bytes(current[path])
            for strategy, hashes in [('full', {}), ('all_hashes', {r['path']: r['hash'] for r in prior}),
                                     ('selective', reusable_hashes(prior))]:
                items, size = exchange(tmp, dict(request, hashes=hashes) if hashes else request)
                totals[strategy] += size
                result = prior[0] if items[0]['unchanged'] else items[0]
                if result['content'].encode() != current[path]:
                    raise ValueError('stale content')
    return dict(included=len(paths)-len(excluded), oversized=excluded,
                changed=sum(previous.get(p) != current[p] for p in paths if p not in excluded),
                deleted=len(previous.keys()-current.keys()), bytes=totals)


def trial(name, pins):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(PATH=os.environ['PATH'], HOME=tmp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0')
        def git(*args):
            return subprocess.check_output(['git', *args], cwd=tmp, env=env, timeout=60)
        git('init', '--bare', '--template=', '-q')
        git('fetch', '-q', '--depth=1', '--no-tags', f'https://github.com/pallets/{name}.git', *pins)
        def snapshot(pin):
            result = {}
            for row in git('ls-tree', '-rz', pin, 'src/').split(b'\0'):
                if not row:
                    continue
                meta, path = row.decode().split('\t', 1)
                mode, kind, oid = meta.split()
                if mode in ('100644', '100755') and kind == 'blob' and path.endswith('.py'):
                    result[path] = git('cat-file', 'blob', oid)
            if not result:
                raise ValueError('empty source tree')
            return result
        return dict(pins=pins, **compare_files(*(snapshot(pin) for pin in pins)))


if __name__ == '__main__':
    print(json.dumps({name: trial(name, pins) for name, pins in PAIRS.items()}, indent=2))

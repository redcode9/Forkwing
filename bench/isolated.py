"""macOS offline adapter rehearsal. No live credentials or provider calls."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

if __package__:
    from .compare import DEFAULT, matrix
    from .runner import digest, fixture, revisions, write
else:
    from compare import DEFAULT, matrix
    from runner import digest, fixture, revisions, write

SANDBOX = '/usr/lib/libsandbox.dylib'
PYTHON = Path(sys.executable).resolve()
PROFILE = """(version 1)
(deny default)
(allow sysctl-read)
(allow file-read* file-map-executable (subpath "/System/Library") (subpath "/usr/lib")
    (literal "/dev/null") (literal "/dev/urandom")
    (subpath "/usr/share/zoneinfo") (subpath "/private/var/db/timezone") (literal "/var")
    (subpath (param "RUNTIME")) (subpath (param "ROOT")))
"""
LIMIT = 65536
BOOT = """
import ctypes, resource, sys
lib = ctypes.CDLL('/usr/lib/libsandbox.dylib')
error = ctypes.c_char_p()
params = (ctypes.c_char_p * 5)(b'ROOT', sys.argv[1].encode(), b'RUNTIME',
                              sys.base_prefix.encode(), None)
if lib.sandbox_init_with_parameters(sys.argv[2].encode(), 0, params, ctypes.byref(error)):
    raise SystemExit('sandbox initialization failed: ' + str(error.value))
del sys.argv[1:]
resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))
sys.path.insert(0, '.')
"""


def child(root, source, request, seconds):
    if sys.platform != 'darwin':
        raise RuntimeError('macOS sandbox required; refusing unrestricted execution')
    cmd = [str(PYTHON), '-ISB', '-c', BOOT + source, str(root.resolve()), PROFILE]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.run(cmd, input=json.dumps(request).encode(), cwd=root,
                              env={'HOME': str(root), 'LC_ALL': 'C'}, timeout=seconds,
                              stdout=out, stderr=err)
        if max(out.tell(), err.tell()) >= LIMIT:
            raise RuntimeError('child output limit exceeded')
        out.seek(0)
        err.seek(0)
        if proc.returncode:
            raise RuntimeError(f'child failed ({proc.returncode}): {err.read()[-500:]!r}')
        return out.read()


def evaluate(base, patch, check):
    if not patch.keys() <= base.keys():
        return 'scope'
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        write(root, {**base, **patch})
        script = ("try:\n    exec(" + repr(check) + ")\nexcept AssertionError:\n"
                  "    print('failed')\nelse:\n    print('passed')")
        result = child(root, script, {}, 10).strip()
        if result not in (b'passed', b'failed'):
            raise RuntimeError('invalid evaluator output')
        return result.decode()


def response(raw, limits):
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {'patch', 'tokens', 'cost'}:
        raise ValueError('invalid adapter response')
    patch = data['patch']
    if not isinstance(patch, dict) or any(not isinstance(v, str) for v in patch.values()):
        raise ValueError('expected text replacements')
    for key in ('tokens', 'cost'):
        value = data[key]
        if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
                or (key == 'tokens' and type(value) is not int)):
            raise ValueError('invalid declared ' + key)
        if value > limits[key]:
            raise ValueError('declared ' + key + ' exceeds rehearsal limit')
    return data


def trial(task, rep, arm, source, limits, pins):
    case, tests = fixture(task)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'repo'
        write(root, case['base'])
        actual = revisions(root, task)
        if actual != pins:
            raise RuntimeError('fixture revision mismatch')
        start = time.monotonic()
        usage = {'tokens': None, 'cost': None}
        patch = {}
        try:
            raw = child(root, source, dict(prompt=case['prompt'], arm=arm, limits=limits),
                        limits['seconds'])
        except subprocess.TimeoutExpired:
            outcome = 'timeout'
        else:
            usage = response(raw, limits)
            patch = usage.pop('patch')
            outcome = None
        elapsed = time.monotonic() - start
    if outcome is None:
        outcome = evaluate(case['base'], patch, tests['check'])
    return dict(task=task, rep=rep, arm=arm, host='macOS-offline', synthetic=True,
                seconds=elapsed, success=outcome == 'passed', outcome=outcome,
                critical=outcome == 'scope', diff=digest(patch), pins=pins,
                declared_usage=usage, tokens=None, cost=None,
                tokens_complete=False, cost_complete=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adapter', type=Path, default=Path(__file__).with_name('rehearsal.py'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.adapter.read_text()
    m = json.loads(DEFAULT.read_text())
    m.update(synthetic=True, name='offline-rehearsal', adapter_digest=digest(source),
             limits=dict(seconds=5, tokens=10000, cost=1))
    pins = {}
    for task in m['tasks']:
        case, tests = fixture(task)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            write(root, case['base'])
            pins[task] = revisions(root, task)
        if (evaluate(case['base'], {}, tests['check']) != 'failed' or
                evaluate(case['base'], tests['reference'], tests['check']) != 'passed'):
            raise RuntimeError('fixture calibration failed: ' + task)
    m.update(pins=pins, suite_digest=digest([fixture(t) for t in m['tasks']]))
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'manifest.json').write_text(json.dumps(m, indent=2))
    with (args.output / 'runs.jsonl').open('x') as stream:
        for task, rep, arm in matrix(m):
            row = trial(task, rep, arm, source, m['limits'], pins[task])
            print(json.dumps(dict(row, manifest=digest(m))), file=stream, flush=True)
    print('Offline rehearsal complete. No workflows loaded or model usage measured.')


if __name__ == '__main__':
    main()

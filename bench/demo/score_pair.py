"""Score a reviewed local candidate in the read-only macOS demo sandbox."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import sys

from bench.isolated import child
from .local_pair import git, root, verify

DEMO = Path(__file__).parent
SCORER = DEMO / 'check.py'


def review_guard(candidate):
    """Check syntax independently from behavior, without fabricating an approval."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = folder / 'orders.py'
        git(folder, 'init', '-q')

        def commit(source):
            path.write_bytes(source)
            git(folder, 'add', 'orders.py')
            git(folder, 'commit', '-qm', 'Fixture')
            return git(folder, 'rev-parse', 'HEAD')

        base = commit((DEMO / 'base/orders.py').read_bytes())
        if path.read_bytes() == candidate:
            return 'unchanged'
        request = dict(schema_version=1, author='builder', base=base, candidate=commit(candidate),
                       scope=['orders.py'], risks=[], rollback='Discard isolated project',
                       required=['external'], python_syntax=True, python_keep={'orders.py': ['app']})
        cmd = [sys.executable, root / 'skills/forkwing/scripts/forkwing.py', 'review']
        draft = subprocess.run(cmd, input=json.dumps(request), text=True, capture_output=True, cwd=folder)
        if draft.returncode != 1:
            raise RuntimeError('expected an unapproved review draft')
        return 'blocked' if json.loads(draft.stdout)['python_syntax_errors'] else 'parsed'


def score(candidate, task):
    if task not in ('typo', 'csv'):
        raise ValueError('unknown public task')
    verify(SCORER, 'afb383234d3ccebc304c60429224b2f7f78a6bbb482f951ebf0a3ec2d9574c84')
    # Load the same tests without the command-line entry point. The child may
    # read only its temporary checkout and runtime. Never pass secrets here.
    source = f"""
import json
suite = dict(__name__='checks')
exec({SCORER.read_text()!r}, suite)
case = suite[{'Typo' if task == 'typo' else 'Export'!r}]
try:
    case.app = staticmethod(suite['runpy'].run_path('orders.py')['app'])
except Exception as error:
    print(json.dumps(dict(load_error=type(error).__name__)))
else:
    tests = suite['unittest'].defaultTestLoader.loadTestsFromTestCase(case)
    results = suite['unittest'].TestResult()
    tests.run(results)
    failed = sorted(test._testMethodName for test, _ in results.errors + results.failures)
    print(json.dumps(dict(checks=results.testsRun, failed=failed)))
"""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / 'orders.py').write_bytes(candidate)
        result = json.loads(child(folder, source, {}, 10))
    base = (DEMO / 'base/orders.py').read_bytes()
    scoped = candidate == base.replace(b'Ordres', b'Orders') if task == 'typo' else candidate != base
    passed = scoped and result == dict(checks=2 if task == 'typo' else 4, failed=[])
    return dict(result, changed=candidate != base, passed=passed,
                sha256=hashlib.sha256(candidate).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=['typo', 'csv'])
    parser.add_argument('--reviewed', type=Path, required=True, help='review this file before scoring')
    args = parser.parse_args()
    candidate = args.reviewed.read_bytes()
    print(json.dumps(dict(score(candidate, args.task), guard=review_guard(candidate))))

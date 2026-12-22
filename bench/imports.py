"""Check static local import suggestions against a manually reviewed dependency list."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/forkwing/scripts'
sys.path.insert(0, str(SCRIPTS))
from core.repository import python_imports

EXPECTED = {
    'core/session.py': '',
    'core/recommend.py': 'models eligibility',
    'core/eligibility.py': 'local',
    'forkwing.py': 'handoff engine models contracts adapters failures repository local ledger issue review recommend javascript session',
    'core/review.py': 'contracts issue repository',
    'core/issue.py': 'contracts engine',
    'core/javascript.py': 'repository',
    'core/ledger.py': 'contracts coordinator',
    'core/local.py': 'contracts',
    'core/coordinator.py': 'contracts engine policy',
    'core/models.py': 'contracts',
    'core/failures.py': 'contracts handoff',
    'core/adapters.py': 'models coordinator contracts',
    'core/engine.py': 'contracts policy models',
    'core/handoff.py': 'contracts engine',
    'core/policy.py': 'models contracts',
    'core/contracts.py': '',
    'core/repository.py': '',
}


def main():
    hits = total = 0
    misses, extras = [], []
    for path, modules in EXPECTED.items():
        expected = {'core/' + module + '.py' for module in modules.split()}
        result = python_imports(dict(root=SCRIPTS, path=path))
        if result['truncated']:
            raise ValueError('incomplete file inventory')
        found = set(result['paths'])
        hits += len(found & expected)
        total += len(expected)
        misses.extend((path, p) for p in sorted(expected - found))
        extras.extend((path, p) for p in sorted(found - expected))
    print(json.dumps(dict(files=len(EXPECTED), hits=hits, expected=total,
                          misses=misses, extras=extras)))
    return int(bool(misses or extras))


if __name__ == '__main__':
    sys.exit(main())

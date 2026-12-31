"""One comparison per model. Keep the final questions out of the run log."""
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median

HOSTS = ('pi', 'opencode', 'opencode1', 'claude', 'codex')
WAYS = ('plain', 'relay')
PARTS = ('think', 'loop', 'slim', 'start', 'finish')
DEV = ('spelling', 'list', 'caller', 'resume', 'wish', 'crash', 'refunds', 'vague')


def budget(plan):
    """Slots per server, seconds per session and seconds per machine."""
    split = plan['model'] == 'qwen'
    if plan['suite'] == 'relay-dev':
        return (2, 340, 7200) if split else (2, 900, 21600)
    # Leave room for both sides of one retry.
    return (2, 310, 21600) if split else (2, 900, 32400)


def tasks(plan):
    if plan['suite'] == 'relay-final':
        return plan['tasks']
    return DEV[:3] if plan['model'] == 'qwen' else DEV


def schedule(plan):
    for i, task in enumerate(tasks(plan)):
        for j, host in enumerate(HOSTS):
            for way in WAYS[::-1] if (i + j) % 2 else WAYS:
                yield host, task, 1, way


def seed(host, task):
    return int(hashlib.sha256(f'2212/{host}/{task}'.encode()).hexdigest()[:7], 16)


def holdout(folder):
    """Read data only. The disposable offline judge runs the checks."""
    files = sorted(folder.glob('*.json'))
    if len(files) != 12 or any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError('expected twelve JSON files')
    cases = {}
    for file in files:
        name = file.stem
        if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,47}', name) or name in DEV:
            raise ValueError('use new, short task IDs')
        case = json.loads(file.read_text())
        if not isinstance(case, dict):
            raise ValueError('expected task object')
        case.setdefault('dirty', {})
        case.setdefault('old', {})
        fields = {'base', 'dirty', 'old', 'checks', 'reference'}
        if (set(case) != fields | {'prompt'} or any(not isinstance(case[k], dict) for k in fields)
                or not isinstance(case['prompt'], str)
                or not case['prompt'].strip() or not case['checks'] or not case['reference']):
            raise ValueError('expected an every_task case')
        for field in fields:
            for key, value in case[field].items():
                if not isinstance(value, str) or not re.fullmatch(r'[\w-][\w.-]*(?:/[\w-][\w.-]*)*', key):
                    raise ValueError('invalid path or text')
                if field == 'checks':
                    if not value.strip() or key in case['old']:
                        raise ValueError('empty or overlapping check')
                elif (Path(key).name == 'SKILL.md' or len(value.encode()) >= 60000
                      or Path(key).suffix not in ('.py', '.md', '.json', '.toml', '.cjs', '.js', '.mjs')):
                    raise ValueError('unsupported project file')
        start = {**case['base'], **case['dirty']}
        if any(start.get(k) != v for k, v in case['old'].items()):
            raise ValueError('old tests must match the starting files')
        cases[name] = case
    if len({c['prompt'] for c in cases.values()}) != 12:
        raise ValueError('duplicate prompt')
    return cases


def prepare(plan, cases):
    from bench import every_task, hosted_check
    from bench.runner import digest
    if plan['suite'] == 'relay-final':
        if len(cases) != 12 or sorted(cases) != plan['tasks'] or digest(cases) != plan['digest']:
            raise ValueError('different final tasks')
        known = {c['prompt'] for c in every_task.SUITE.values()} | {hosted_check.load(t)[0] for t in DEV[5:]}
        if any(c['prompt'].strip() in known for c in cases.values()):
            raise ValueError('development request in final tasks')
    else:
        cases = {task: case.copy() for task, case in every_task.SUITE.items()}
        for task in DEV[5:]:
            prompt, base, dirty, checks = hosted_check.load(task)
            old = {k: v for k, v in base.items() if Path(k).name.startswith('test_')}
            cases[task] = dict(prompt=prompt, base=base, dirty=dirty, checks=checks, old=old,
                               reference=hosted_check.sources(hosted_check.LARGE / task / 'reference'))
    for task in tasks(plan):
        case = cases[task]
        start = {**case['base'], **case['dirty']}
        before = every_task.grade(task, start, case)
        after = every_task.grade(task, {**start, **case['reference']}, case)
        if not before['failed'] or any(after.values()):
            raise RuntimeError('invalid start or reference for ' + task)
        checks = case['checks'].keys() | case['old'].keys()
        case['passing'] = checks.difference(before['failed'], before['broken'])
    return cases


def grade(task, files, case):
    """A test that already failed still needs a fix. Only new failures count as faults."""
    from bench import every_task
    result = every_task.grade(task, files, case)
    passing = case['passing']
    failed = result['failed'] + [k for k in result['broken'] if k not in passing]
    broken = sorted(passing.intersection(result['broken'] + result['failed']))
    return dict(failed=failed, broken=broken)


def reason(row):
    if row['solved']:
        return ''
    if row['exit'] == 'timeout':
        return 'time'
    if row['exit'] != 0 or row.get('errors'):
        return 'error'
    if not row.get('changed'):
        return 'no change'
    return 'wrong change' if row.get('tested') else 'wrong change, test not run'


def secondary(plan, rows):
    yield ''
    yield '| Host | Task | Way | Result | Hidden pass | All pass | Changed | Tested |'
    yield '|---' * 8 + '|'
    for r in rows:
        failed, broken = r.get('failed'), r.get('broken')
        passed = None if failed is None or broken is None else not (failed or broken)
        hidden, tested = r.get('hidden'), r.get('tested')
        if 'hidden' not in r and plan['suite'] == 'relay-dev' and failed is not None:
            hidden = not failed  # All old tests in development passed at the start.
        if 'invalid receipt' in r.get('errors', []) and not tested:
            tested = None
        states = [hidden, passed, r.get('changed'), tested]
        cells = [r['host'], r['task'], r['way'], reason(r) or 'solved']
        cells.extend('?' if v is None else 'yes' if v else 'no' for v in states)
        yield '| ' + ' | '.join(cells) + ' |'


def report(plan, rows, retries):
    from . import failed_host
    pairs = {}
    for order, (row, expected) in enumerate(zip(rows, schedule(plan))):
        key = tuple(row[k] for k in ('host', 'task', 'rep', 'way'))
        if (key != expected or row['order'] != order or row['model'] != plan['model']
                or row['seed'] != seed(*key[:2]) or row['without'] != plan.get('without', '')
                or row.get('think', '') != plan.get('think', '')
                or row['standin'] != plan.get('standin', False)):
            raise ValueError('unexpected relay record')
        if row['solved'] and (row['exit'] != 0 or row['errors'] or row['failed'] or row['broken']):
            raise ValueError('invalid solve')
        pairs.setdefault(key[:2], {})[row['way']] = row
    if len(rows) != len(pairs) * 2:
        raise ValueError('partial or duplicate pair')
    # Keep both attempts visible. A second interruption leaves no score for either side.
    missing = {(r['host'], r['task']) for r in rows if failed_host(r) and r['order'] not in retries}
    counted = [r for r in rows if (r['host'], r['task']) not in missing]
    both, gain, loss = [], 0, 0
    for key, pair in pairs.items():
        a, b = (pair[w] for w in WAYS)
        if (any(a[k] != b[k] for k in ('machine', 'gpu', 'slot', 'rate'))
                or 'prompt' in a and 'prompt' in b and a['prompt'] != b['prompt']):
            raise ValueError('unmatched conditions')
        if key in missing:
            continue
        gain += b['solved'] and not a['solved']
        loss += a['solved'] and not b['solved']
        if a['solved'] and b['solved']:
            both.append(pair)
    n = gain + loss
    p = sum(math.comb(n, k) for k in range(gain, n + 1)) / 2**n
    fields = ('seconds', 'read', 'written', 'turns')
    measured = both and all(type(r.get(k)) in (int, float) and math.isfinite(r[k]) and r[k] > 0
                            for pair in both for r in pair.values() for k in fields)
    ratio = median(pair['relay']['seconds'] / pair['plain']['seconds'] for pair in both) if measured else None
    lines = ['| Host | Way | Solved | Broken | Faults | Both | Time (s) | Read | Written | Turns |',
             '|---' * 10 + '|']
    safe = True
    for host in (*HOSTS, 'All'):
        counts = []
        for way in WAYS:
            side = [r for r in counted if r['way'] == way and host in ('All', r['host'])]
            shared = [pair[way] for pair in both if host in ('All', pair[way]['host'])]
            solved = sum(r['solved'] for r in side)
            broken = faults = None
            if all(r.get('broken') is not None for r in side):
                broken = sum(bool(r['broken']) for r in side)
                faults = sum(len(r['broken']) for r in side)
            counts.append((solved, broken, faults))
            totals = [round(sum(r[k] for r in shared), 3) if shared and all(r.get(k) is not None for r in shared)
                      else None for k in fields]
            cells = [host, way, f'{solved}/{len(side)}', broken, faults, len(shared), *totals]
            lines.append('| ' + ' | '.join('?' if v is None else str(v) for v in cells) + ' |')
        a, b = counts
        if host == 'All':
            safe &= None not in (*a, *b) and b[1] <= a[1] and b[2] <= a[2]
        else:
            safe &= b[0] >= a[0] - 1
    names = sorted({k for pair in pairs.values() for k in pair['relay'].get('parts', {})})
    lines += ['', '| ' + ' | '.join(['Host', 'Counters received', *names]) + ' |',
              '|---' * (2 + len(names)) + '|']
    for host in HOSTS:
        parts = [pair['relay'].get('parts', {}) for (h, _), pair in pairs.items() if h == host]
        totals = [str(sum(p.get(k, 0) for p in parts)) if any(parts) else '?' for k in names]
        cells = [host, f'{sum(map(bool, parts))}/{len(parts)}', *totals]
        lines.append('| ' + ' | '.join(cells) + ' |')
    lines += ['', '| Host | Task | Plain | Plain (s) | Relay | Relay (s) |', '|---' * 6 + '|']
    for (host, task), pair in pairs.items():
        cells = [host, task]
        for way in WAYS:
            row = pair[way]
            seconds = row.get('seconds')
            cells.extend([reason(row) or 'solved', '?' if seconds is None else str(seconds)])
        lines.append('| ' + ' | '.join(cells) + ' |')
    for host, task in sorted(missing):
        lines += ['', f'Missing after retry: {host} / {task}. Neither side counts.']
    plain = [r for r in counted if r['way'] == 'plain']
    ended = sum(r['exit'] == 0 and not r.get('errors') for r in plain)
    lines += ['', f'{ended}/{len(plain)} plain sessions finished normally. The target is at least 75%.',
              '', 'Secondary results at exit or timeout', *secondary(plan, rows)]
    complete = (len(pairs) == len(tasks(plan)) * len(HOSTS) and not retries
                and not any(map(failed_host, rows)) and ratio is not None)
    verdict = 'incomplete'
    if complete:
        win = safe and (gain > loss and p < .05 and ratio <= 1 or gain == loss and ratio <= .90)
        verdict = ('win' if win else 'no win') if plan['suite'] == 'relay-final' else 'development only'
        if plan.get('standin'):
            verdict = 'pass-through only'
    return dict(table=lines, relay_only=gain, plain_only=loss, p=p, median_ratio=ratio, verdict=verdict)

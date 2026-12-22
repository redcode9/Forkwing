"""Deterministic, task-clustered summaries of externally supplied records."""
import math
import random
import statistics

if __package__:
    from .revisions import valid_revision
else:
    from revisions import valid_revision

ARMS = 'ABCDE'


def matched(manifest, records):
    """Check declared settings and provenance for each matched block."""
    tasks = manifest['tasks']
    reps = manifest['repetitions']
    expected = {(t, r, a) for t in tasks for r in range(reps) for a in ARMS}
    indexed = {}
    for row in records:
        key = (row.get('task'), row.get('rep'), row.get('arm'))
        if key not in expected or key in indexed:
            raise ValueError('unexpected or duplicate record')
        if type(row.get('success')) is not bool:
            raise ValueError('invalid success')
        for field in ('seconds', 'tokens', 'cost'):
            value = row.get(field)
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                raise ValueError('invalid ' + field)
        indexed[key] = row
    reasons = []
    if set(indexed) != expected:
        reasons.append('incomplete matrix')
    pins = {a: manifest['arms'][a].get('revision') for a in ARMS}
    if not all(map(valid_revision, pins.values())):
        reasons.append('unpinned revisions')
    if not manifest.get('host') or not manifest.get('model'):
        reasons.append('missing host or model')
    if any(row.get('host') != manifest.get('host') or row.get('model') != manifest.get('model') or
           row.get('revision') != pins.get(row.get('arm')) or
           not isinstance(row.get('provenance'), str) or not row['provenance'].strip()
           for row in records):
        reasons.append('unmatched host, model or provenance')
    # Provenance identifies a shared run configuration within each matched block.
    for t in tasks:
        for r in range(reps):
            block = [indexed.get((t, r, a)) for a in ARMS]
            if all(block) and len({str(x.get('provenance')) for x in block}) != 1:
                reasons.append('unmatched host, model or provenance')
    if len(indexed) != len(expected) or reasons:
        return {'eligible': False, 'reasons': sorted(set(reasons)), 'comparisons': {}}

    return {'eligible': True, 'reasons': []}


def analyze(manifest, records, samples=10000, seed=1081):
    status = matched(manifest, records)
    if not status['eligible']:
        return status
    tasks = manifest['tasks']
    reps = manifest['repetitions']
    indexed = {(x['task'], x['rep'], x['arm']): x for x in records}

    def metric(rows, field):
        if field == 'failure_rate':
            return sum(not x['success'] for x in rows) / len(rows)
        if field in ('tokens', 'cost') and any(x.get(field + '_complete') is not True for x in rows):
            return None
        if any(x.get(field) is None for x in rows):
            return None
        if field == 'seconds':
            return statistics.median(x[field] for x in rows)
        successes = sum(x['success'] for x in rows)
        return sum(x[field] for x in rows) / successes if successes else None

    def delta(ts, arm, field):
        e = metric([indexed[t, r, 'E'] for t in ts for r in range(reps)], field)
        b = metric([indexed[t, r, arm] for t in ts for r in range(reps)], field)
        return None if e is None or b is None else e - b

    rng = random.Random(seed)
    draws = [[rng.choice(tasks) for _ in tasks] for _ in range(samples)]
    result = {}
    for arm in 'ABCD':
        result[arm] = {}
        for field in ('failure_rate', 'seconds', 'tokens', 'cost'):
            estimate = delta(tasks, arm, field)
            values = [delta(draw, arm, field) for draw in draws] if estimate is not None else []
            # Undefined resamples cannot support a percentile interval.
            interval = None
            if values and all(v is not None for v in values):
                values.sort()
                interval = [values[int(.025 * (samples - 1))], values[int(.975 * (samples - 1))]]
                # Resampling identical tasks shows no spread. That does not prove a value.
                if interval[0] == interval[1]:
                    interval = None
            result[arm][field] = {'difference_e_minus_arm': estimate, 'ci95': interval}
    coverage = {arm: {field: sum(row.get(field) is not None and
                     (field == 'seconds' or row.get(field + '_complete') is True)
                     for row in records if row['arm'] == arm)
                     for field in ('tokens', 'cost', 'seconds')} for arm in ARMS}
    return {'eligible': True, 'reasons': [], 'comparisons': result,
            'samples': samples, 'seed': seed, 'runs_per_arm': len(tasks)*reps, 'coverage': coverage,
            'note': 'Descriptive only; provenance and isolation require independent verification.'}

"""Opt-in synthetic queue simulation; no live workers or model outcomes."""
import argparse
import json
import math
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'))
from core.engine import compatible_batch, conflict


def make_jobs(seed, count=24):
    if not 1 <= count <= 32:
        raise ValueError('count must be between 1 and 32')
    rng = random.Random(seed)
    jobs = []
    for i in range(count):
        duration = rng.randint(2, 20)
        resources = [f'resource-{rng.randrange(6)}']
        if rng.random() < .5:
            resources.append('shared-bottleneck')
        jobs.append(dict(id=i, duration=duration, estimate=max(1, duration + rng.randint(-8, 8)),
                         fails=rng.random() < .1, resources=resources, reads=[], writes=[]))
    return jobs


def simulate(jobs, policy, starvation_after=50):
    if policy not in ('serial', 'greedy', 'search') or not jobs or len(jobs) > 32:
        raise ValueError('invalid policy or job count')
    nodes = {j['id']: j for j in jobs}
    if len(nodes) != len(jobs):
        raise ValueError('duplicate job id')
    waiting = set(nodes)
    active = {}  # job id -> finish time
    waits = []
    now = 0
    slots = 1 if policy == 'serial' else 3
    while waiting or active:
        eligible = [k for k in waiting if not any(conflict(nodes[k], nodes[a], True) for a in active)]
        order = sorted(eligible, key=lambda k: (-nodes[k]['estimate'], k))
        free = slots - len(active)
        batch = []
        if free and order:
            if policy == 'search':
                batch = compatible_batch(nodes, order, {k: nodes[k]['estimate'] for k in order}, free, True)
            else:
                for k in order:
                    if not any(conflict(nodes[k], nodes[a], True) for a in batch):
                        batch.append(k)
                        if len(batch) == free:
                            break
        for k in batch:
            waiting.remove(k)
            waits.append(now)
            active[k] = now + nodes[k]['duration']
        if active:
            now = min(active.values())
            active = {k: end for k, end in active.items() if end > now}
        elif waiting:
            raise RuntimeError('queue cannot advance')
    waits.sort()
    return dict(completed=len(jobs), p95_wait=waits[math.ceil(.95 * len(waits))-1],
                starved=sum(w > starvation_after for w in waits), makespan=now,
                wasted_work=sum(j['duration'] for j in jobs if j['fails']),
                integration_failures=sum(j['fails'] for j in jobs))


def study(seed=1081, runs=100, count=24):
    if runs < 1:
        raise ValueError('runs must be positive')
    outcomes = {p: [] for p in ('serial', 'greedy', 'search')}
    for i in range(runs):
        jobs = make_jobs(seed + i, count)
        for policy in outcomes:
            outcomes[policy].append(simulate(jobs, policy))
    fields = ('p95_wait', 'starved', 'makespan', 'wasted_work', 'integration_failures')
    return dict(seed=seed, runs=runs, jobs_per_run=count, starvation_after=50,
                mean={p: {f: round(sum(r[f] for r in rows) / runs, 2) for f in fields}
                      for p, rows in outcomes.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=1081)
    parser.add_argument('--runs', type=int, default=100)
    parser.add_argument('--count', type=int, default=24)
    args = parser.parse_args()
    print(json.dumps(study(args.seed, args.runs, args.count), indent=2))

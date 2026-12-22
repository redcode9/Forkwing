"""Simulate list scheduling on two identical slots using Forkwing graph priority."""
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'))
from core.engine import graph


def priority(deps, estimates):
    nodes = [dict(id=k, needs=parents, role='builder', reads=[], writes=[], resources=[],
                  risk='low', output=k, checks=['test']) for k, parents in deps.items()]
    for node in nodes:
        if node['id'] in estimates:
            node['estimated_ms'] = estimates[node['id']]
    return list(graph(dict(schema_version=1, nodes=nodes)))


def makespan(deps, durations, order):
    now, done, running = 0, set(), {}
    while len(done) < len(order):
        for k in order:
            if len(running) == 2:
                break
            if k not in done and k not in running and done.issuperset(deps[k]):
                running[k] = now + durations[k]
        now = min(running.values())
        for k in list(running):
            if running[k] == now:
                done.add(k)
                del running[k]
    return now


def simulate(count=500, seed=1081):
    rng = random.Random(seed)
    summary = {k: dict(faster=0, equal=0, slower=0, total_ms=0)
               for k in ('depth', 'exact', 'noisy', 'shuffled')}
    for _ in range(count):
        ids = list('abcdefghij')
        deps = {k: [p for p in ids[:i] if rng.random() < .2] for i, k in enumerate(ids)}
        actual = {k: rng.randint(1, 100) for k in ids}
        noisy = {k: max(1, round(t * rng.uniform(.5, 1.5))) for k, t in actual.items()}
        shuffled = dict(zip(ids, rng.sample(list(actual.values()), len(ids))))
        baseline = makespan(deps, actual, priority(deps, {}))
        for mode, estimates in [('depth', {}), ('exact', actual), ('noisy', noisy),
                                ('shuffled', shuffled)]:
            elapsed = makespan(deps, actual, priority(deps, estimates))
            row = summary[mode]
            row['total_ms'] += elapsed
            row['faster' if elapsed < baseline else 'slower' if elapsed > baseline else 'equal'] += 1
    return dict(synthetic=True, seed=seed, graphs=count, slots=2, results=summary)


if __name__ == '__main__':
    print(json.dumps(simulate(), indent=2))

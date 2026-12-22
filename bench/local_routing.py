"""Paired synthetic decisions for one task class. Never execute a model."""
import json
import math
import random
from statistics import median
from time import perf_counter_ns

from pathlib import Path
import sys

from bench.local_controls import request
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'))
from core.recommend import recommend


def study(seed=1081, runs=1000):
    rng = random.Random(seed)
    arms = {key: [] for key in ('fixed', 'cheapest', 'recommend')}
    overhead = []
    for _ in range(runs):
        data = request()
        quality = {'a': .98, 'b': rng.choice([.80, .97]), 'c': .96}
        count = rng.choice([10, 500, 1000])
        outcome = rng.random()
        for row in data['options']:
            key = row['policy']['model']
            n = 1000 if key == 'a' else count
            row.update(independent_tasks=n, accepted=sum(rng.random() < quality[key] for _ in range(n)))
        start = perf_counter_ns()
        choice = recommend(data, now=120)['model']
        overhead.append((perf_counter_ns() - start) / 1000)
        for arm, name in [('fixed', 'a'), ('cheapest', 'b'), ('recommend', choice)]:
            row = data['options']['abc'.index(name)]
            arms[arm].append((outcome < quality[name], row['cost_units'], row['latency_ms'],
                              quality[name] < data['floor'], name == 'a'))
    result = {}
    for key, rows in arms.items():
        passed, costs, times, below, kept = zip(*rows)
        result[key] = dict(passed=sum(passed), cost=sum(costs), p95_ms=sorted(times)[math.ceil(.95 * runs) - 1],
                           below_floor=sum(below), default=sum(kept))
    return dict(seed=seed, runs=runs, arms=result, first_us=overhead[0],
                median_us=median(overhead[1:]), p95_us=sorted(overhead[1:])[math.ceil(.95 * (runs - 1)) - 1])


if __name__ == '__main__':
    print(json.dumps(study(), indent=2))

"""Static first-wave ablation. Every batch is scored against identical file claims."""
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'))
from core.engine import compatible_batch, conflict


def greedy(nodes, order, slots):
    batch = []
    for k in order:
        if not any(conflict(nodes[k], nodes[j], True) for j in batch):
            batch.append(k)
            if len(batch) == slots:
                break
    return batch


def run(seed=1081, waves=500):
    rng = random.Random(seed)
    scores = dict(serial=0, greedy=0, search=0)
    micros = dict(greedy=0, search=0)
    better = 0
    narrower = 0
    for _ in range(waves):
        weights = {i: rng.randint(1, 10) for i in range(10)}
        nodes = {i: dict(writes=[], reads=[], resources=rng.sample(range(7), rng.randint(1, 3)))
                 for i in weights}
        order = sorted(nodes, key=lambda k: (-weights[k], k))
        start = time.perf_counter_ns()
        old = greedy(nodes, order, 3)
        middle = time.perf_counter_ns()
        new = compatible_batch(nodes, order, weights, 3, True)
        end = time.perf_counter_ns()
        micros['greedy'] += (middle-start)/1000
        micros['search'] += (end-middle)/1000
        before, after = [sum(weights[i] for i in batch) for batch in (old, new)]
        if before > after:
            raise AssertionError('greedy feasible solution lost')
        scores['serial'] += weights[order[0]]
        scores['greedy'] += before
        scores['search'] += after
        better += after > before
        narrower += len(new) < len(old)
    return dict(synthetic=True, seed=seed, waves=waves, summed_rank=scores,
                improved=better, narrower=narrower,
                mean_microseconds={k: round(v/waves, 2) for k, v in micros.items()})


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))

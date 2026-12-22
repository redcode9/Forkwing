"""Simulate selection risk with known Bernoulli probabilities, unrelated to model brands."""
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'))
from core.models import route


def simulate(seed=1081, trials=1000):
    rng = random.Random(seed)
    summary = {}
    for cheap_quality in (.8, .96):
        counts = {mode: dict(cheap=0, expensive=0, inherited=0) for mode in ('point', 'lower')}
        for _ in range(trials):
            catalog = []
            for name, cost, n, prob in [('cheap', 1, 10, cheap_quality), ('expensive', 3, 500, .99)]:
                wins = sum(rng.random() < prob for _ in range(n))
                catalog.append(dict(id=name, role='builder', comparable=True, available=True,
                                    provider='sim', authorized=True, data_allowed=True, cost=cost,
                                    quality=wins/n, independent_tasks=n, accepted=wins, held_out=True))
            for mode in counts:
                runtime = dict(provider='sim', capabilities=dict(select_child_model=True),
                               catalog=catalog, quality_floor=.9, conservative_routing=mode == 'lower')
                counts[mode][route(runtime, 'builder') or 'inherited'] += 1
        summary[str(cheap_quality)] = counts
    return dict(synthetic=True, seed=seed, trials_per_scenario=trials, counts=summary)


if __name__ == '__main__':
    print(json.dumps(simulate(), indent=2))

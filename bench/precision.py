"""Sensitivity of the preregistration candidate to independent repository count."""
import json
import math
import random

if __package__:
    from .competitive import bounds
else:
    from competitive import bounds


def simulate(seed=1081, trials=200, sizes=(40, 400, 4600, 10000)):
    """One paired observation per repository repeated unchanged within each cluster."""
    rng = random.Random(seed)
    report = []
    for n in sizes:
        passed = 0
        for _ in range(trials):
            # Paired success differences: +1 with p=.15, -1 with p=.05, otherwise 0.
            delta = sum(1 if u < .15 else -1 if u < .20 else 0
                        for u in (rng.random() for _ in range(n))) / n
            # Construct compatible success marginals; only their difference matters here.
            base = dict(success=(1-delta)/2, seconds=1, conflict=0, tokens=1, cost=1)
            e = dict(base, success=(1+delta)/2)
            result = bounds(dict(B=base, C=base, E=e), dict(seconds=1, tokens=1, cost=1), 1/n)
            passed += result['B']['meets']['quality']
        report.append(dict(repositories=n, success_margin=2*math.sqrt(math.log(300)/(2*n)),
                           quality_passes=passed))
    return dict(synthetic=True, seed=seed, trials=trials, one_comparator_only=True, results=report)


if __name__ == '__main__':
    print(json.dumps(simulate(), indent=2))

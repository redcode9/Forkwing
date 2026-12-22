"""Synthetic clustered sensitivity screen; not a sample-size recommendation."""
import argparse
import json
import random
from .competitive import FIELDS, betting_bounds, bounds

LIMITS = dict(seconds=10, tokens=100, cost=1)
EDGES = dict(success_edge=dict(success=.75), conflict_edge=dict(conflict=.10),
             token_edge=dict(tokens=.85 * 70 * .99 / .7))
SCENARIOS = ('null_tie', 'rare_conflicts', 'missing_usage', 'heterogeneous_clusters',
             'alternative', *EDGES)


def parameters(name):
    baseline = dict(success=.7, seconds=7, tokens=70, cost=.7, conflict=.10)
    treatment = dict(baseline)
    if name == 'alternative':
        treatment = dict(success=.9, seconds=3, tokens=30, cost=.3, conflict=.02)
    if name == 'rare_conflicts':
        baseline['conflict'] = treatment['conflict'] = .005
    if name in EDGES:
        # One endpoint sits exactly on its margin. Every gate pass is an error.
        treatment = dict(success=.99, seconds=1, tokens=5, cost=.05, conflict=0)
        treatment.update(EDGES[name])
    return {'B': baseline, 'C': dict(baseline), 'E': treatment}


def covers(result, truth):
    for arm in 'BC':
        b, e, r = truth[arm], truth['E'], result[arm]
        if (r['success_difference_lower'] > e['success'] - b['success'] + 1e-12
                or r['seconds_difference_upper'] < e['seconds'] - b['seconds'] - 1e-12
                or r['conflict_risk_difference_upper'] < e['conflict'] - b['conflict'] - 1e-12):
            return False
        for field in ('tokens', 'cost'):
            upper = r['per_success_ratio_upper'][field]
            true_ratio = (e[field] / e['success']) / (b[field] / b['success'])
            if upper is not None and upper < true_ratio - 1e-12:
                return False
    return True


def screen(seed=1081, studies=100, clusters=200):
    if type(studies) is not int or studies < 1 or type(clusters) is not int or clusters < 2:
        raise ValueError('positive studies and at least two clusters required')
    rng = random.Random(seed)
    scenarios = {}
    for name in SCENARIOS:
        truth = parameters(name)
        stats = dict(studies=studies, evaluated=0, missing_usage=0,
                     methods={m: dict(covered=0, gate_passed=0) for m in ('hoeffding', 'betting')})
        for _ in range(studies):
            draws = {a: {f: [] for f in FIELDS} for a in truth}
            for i in range(clusters):
                # A shared latent cluster type induces within-cluster correlation.
                offset = rng.choice((-.15, .15)) if name == 'heterogeneous_clusters' else 0
                shared = rng.random()
                for a, params in truth.items():
                    for field in FIELDS:
                        if field == 'success':
                            value = float(shared < params[field] + offset)
                        elif field == 'conflict':
                            value = float(rng.random() < params[field])
                        else:
                            value = params[field]
                        draws[a][field].append(value)
            if name == 'missing_usage':
                # One unavailable token observation makes the study ineligible.
                stats['missing_usage'] += 1
                continue
            stats['evaluated'] += 1
            means = {a: {f: sum(v) / clusters for f, v in by.items()} for a, by in draws.items()}
            results = dict(hoeffding=bounds(means, LIMITS, 1 / clusters),
                           betting=betting_bounds(draws, LIMITS))
            for method, result in results.items():
                row = stats['methods'][method]
                row['covered'] += covers(result, truth)
                row['gate_passed'] += all(all(r['meets'].values()) for r in result.values())
        scenarios[name] = stats
    return dict(seed=seed, clusters=clusters, limits=LIMITS, scenarios=scenarios)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=1081)
    parser.add_argument('--studies', type=int, default=100)
    parser.add_argument('--clusters', type=int, default=200)
    args = parser.parse_args()
    print(json.dumps(screen(args.seed, args.studies, args.clusters), indent=2))

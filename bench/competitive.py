"""One-sided simultaneous bounds for the stronger, five-objective claim."""
import math
from collections import Counter
from statistics import median

if __package__:
    from .efficiency import eligibility
else:
    from efficiency import eligibility


def bounds(means, limits, concentration):
    # 6 paired differences and 9 marginal bounds for shared ratio components.
    radius = math.sqrt(math.log(15 / .05) * concentration / 2)
    e = means['E']
    result = {}
    for arm in 'BC':
        b = means[arm]
        success = e['success'] - b['success'] - 2 * radius
        seconds = e['seconds'] - b['seconds'] + 2 * limits['seconds'] * radius
        conflict = e['conflict'] - b['conflict'] + 2 * radius
        ratios = {}
        for field in ('tokens', 'cost'):
            upper = e[field] + radius * limits[field]
            lower = b[field] - radius * limits[field]
            denom = e['success'] - radius
            ratios[field] = (upper * min(1, b['success'] + radius) / (lower * denom)
                             if lower > 0 and denom > 0 and b['success'] > 0 else None)
        passed = dict(quality=success > .05, latency=seconds < 0, conflicts=conflict < 0,
                      tokens=ratios['tokens'] is not None and ratios['tokens'] < .85,
                      cost=ratios['cost'] is not None and ratios['cost'] < 1)
        result[arm] = dict(success_difference_lower=success, seconds_difference_upper=seconds,
                           conflict_risk_difference_upper=conflict, per_success_ratio_upper=ratios,
                           meets=passed)
    return result


def assess(m, rows):
    """Requires a complete, structurally validated matrix from compare()."""
    reasons = eligibility(m, rows)
    repos = m.get('repositories')
    if (not isinstance(repos, dict) or set(repos) != set(m['tasks'])
            or any(not isinstance(v, str) or not v.strip() for v in repos.values())
            or len(set(repos.values())) < 2):
        reasons.append('requires independent repository IDs for all tasks')
    if any(r.get('cost_complete') is not True or r.get('cost') is None or
           type(r.get('conflict')) is not bool for r in rows):
        reasons.append('requires measured costs and explicit conflict flags')
    if m.get('analysis') != 'repository-hoeffding-v1':
        reasons.append('freeze the repository analysis before collection')
    if reasons:
        return dict(status='inconclusive', reasons=reasons, comparisons={})
    categories = m['categories']
    counts = Counter(categories.values())
    weights = {t: 1 / (len(counts) * counts[c]) for t, c in categories.items()}
    clusters = Counter()
    for task, weight in weights.items():
        clusters[repos[task]] += weight
    concentration = math.fsum(w*w for w in clusters.values())
    fields = ('success', 'seconds', 'tokens', 'cost', 'conflict')
    means, summary = {}, {}
    for arm in 'ABCDE':
        runs = [r for r in rows if r['arm'] == arm]
        avg = {k: math.fsum(weights[r['task']] * r[k] for r in runs) / m['repetitions']
               for k in fields}
        means[arm] = avg
        times = sorted(r['seconds'] for r in runs)
        by_class = Counter()
        for r in runs:
            by_class[categories[r['task']]] += int(r['success'])
        summary[arm] = dict(means=avg, p50_seconds=median(times),
                            p95_seconds=times[math.ceil(.95 * len(times))-1],
                            success_by_class={c: by_class[c]/(n*m['repetitions']) for c,n in counts.items()},
                            per_success={k: avg[k]/avg['success'] if avg['success'] else None
                                         for k in ('tokens', 'cost')})
    comparisons = bounds(means, m['limits'], concentration)
    passed = all(all(v['meets'].values()) for v in comparisons.values())
    return dict(status='meets joint bounds on declared data' if passed else 'inconclusive',
                repositories=len(clusters), effective_repositories=1/concentration,
                family_confidence=.95, arms=summary, comparisons=comparisons,
                assumptions='Independent repository clusters, fixed weights and enforced caps. Verify externally.')

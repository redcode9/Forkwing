"""One-sided simultaneous bounds for the stronger, five-objective claim."""
import math
from collections import Counter
from statistics import median

if __package__:
    from .betting import lower, upper
    from .efficiency import eligibility
else:
    from betting import lower, upper
    from efficiency import eligibility

FIELDS = ('success', 'seconds', 'tokens', 'cost', 'conflict')
ANALYSES = ('repository-hoeffding-v1', 'repository-betting-v1')
# 6 paired differences and 9 marginal bounds for shared ratio components.
FAMILY = 15


def verdict(success, seconds, conflict, ratios):
    passed = dict(quality=success > .05, latency=seconds < 0, conflicts=conflict < 0,
                  tokens=ratios['tokens'] is not None and ratios['tokens'] < .85,
                  cost=ratios['cost'] is not None and ratios['cost'] < 1)
    return dict(success_difference_lower=success, seconds_difference_upper=seconds,
                conflict_risk_difference_upper=conflict, per_success_ratio_upper=ratios,
                meets=passed)


def betting_bounds(values, limits):
    """Bound the same 15 means as bounds(), from one summary per repository and arm."""
    alpha = .05 / FAMILY

    def difference(arm, field, bound):
        # Map a paired difference from [-1, 1] to [0, 1].
        pairs = zip(values['E'][field], values[arm][field], strict=True)
        return 2 * bound([(e - b + 1) / 2 for e, b in pairs], alpha) - 1

    def scaled(arm, field):
        return [x / limits[field] for x in values[arm][field]]

    values = {a: dict(values[a], seconds=scaled(a, 'seconds')) for a in 'BCE'}
    wins = lower(values['E']['success'], alpha)
    result = {}
    for arm in 'BC':
        baseline = upper(values[arm]['success'], alpha)
        ratios = {}
        for field in ('tokens', 'cost'):
            spent = lower(scaled(arm, field), alpha)
            ratios[field] = (upper(scaled('E', field), alpha) * baseline / (spent * wins)
                             if spent > 0 and wins > 0 and any(values[arm]['success']) else None)
        result[arm] = verdict(difference(arm, 'success', lower),
                              limits['seconds'] * difference(arm, 'seconds', upper),
                              difference(arm, 'conflict', upper), ratios)
    return result


def bounds(means, limits, concentration):
    radius = math.sqrt(math.log(FAMILY / .05) * concentration / 2)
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
        result[arm] = verdict(success, seconds, conflict, ratios)
    return result


def balanced(m):
    """Betting needs repositories that are draws from one population."""
    mixes = {}
    for task, repository in m['repositories'].items():
        mixes.setdefault(repository, Counter())[m['categories'][task]] += 1
    mixes = list(mixes.values())
    return all(mix == mixes[0] for mix in mixes)


def summaries(m, rows, weights):
    """Average each arm within a repository, in the frozen manifest order."""
    order = list(dict.fromkeys(m['repositories'][t] for t in m['tasks']))
    values = {a: {f: dict.fromkeys(order, 0.) for f in FIELDS} for a in 'BCE'}
    for r in rows:
        if r['arm'] in values:
            for f in FIELDS:
                values[r['arm']][f][m['repositories'][r['task']]] += (
                    weights[r['task']] * len(order) * r[f] / m['repetitions'])
    # Rounding can leave a mean of ones a hair above its cap.
    caps = dict(m['limits'], success=1, conflict=1)
    return {a: {f: [min(x, caps[f]) for x in v.values()] for f, v in by.items()}
            for a, by in values.items()}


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
    if m.get('analysis') not in ANALYSES:
        reasons.append('freeze the repository analysis before collection')
    elif m['analysis'] == 'repository-betting-v1' and not reasons and not balanced(m):
        reasons.append('requires the same class mix in every repository')
    if reasons:
        return dict(status='inconclusive', reasons=reasons, comparisons={})
    categories = m['categories']
    counts = Counter(categories.values())
    weights = {t: 1 / (len(counts) * counts[c]) for t, c in categories.items()}
    clusters = Counter()
    for task, weight in weights.items():
        clusters[repos[task]] += weight
    concentration = math.fsum(w*w for w in clusters.values())
    means, summary = {}, {}
    for arm in 'ABCDE':
        runs = [r for r in rows if r['arm'] == arm]
        avg = {k: math.fsum(weights[r['task']] * r[k] for r in runs) / m['repetitions']
               for k in FIELDS}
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
    if m['analysis'] == 'repository-betting-v1':
        comparisons = betting_bounds(summaries(m, rows, weights), m['limits'])
    else:
        comparisons = bounds(means, m['limits'], concentration)
    passed = all(all(v['meets'].values()) for v in comparisons.values())
    return dict(status='meets joint bounds on declared data' if passed else 'inconclusive',
                analysis=m['analysis'], repositories=len(clusters), effective_repositories=1/concentration,
                family_confidence=.95, arms=summary, comparisons=comparisons,
                assumptions='Independent repository clusters, fixed weights and enforced caps. Verify externally.')

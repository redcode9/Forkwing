"""Recommend one local model without changing the user's selection."""
from .models import quality_lower_bound

from .eligibility import eligible


def _units(value):
    return type(value) is int and 0 <= value < 2**53


def _fits(request, row, now):
    policy, observed = row.get('policy'), row.get('observation')
    if not eligible(policy, observed, now=now):
        return False
    if any(request.get(k) != policy[k] for k in ('provider', 'session')):
        return False
    if request['task'] != row.get('task') or row.get('measured_pin') != policy['model_pin']:
        return False
    for actual, limit in ((request.get('tokens'), observed.get('remaining_tokens')),
                          (row.get('latency_ms'), request.get('max_latency_ms')),
                          (row.get('cost_units'), request.get('max_cost_units'))):
        if not _units(actual) or not _units(limit) or actual > limit:
            return False
    return True


def recommend(request, *, now):
    """Use only externally verified rows for a single task class and run."""
    options = request.get('options')
    floor = request.get('floor')
    task = request.get('task')
    if (not isinstance(options, list) or not 1 <= len(options) <= 128
            or not isinstance(task, str) or not task.strip()
            or type(floor) not in (int, float) or not 0 <= floor <= 1):
        raise ValueError('invalid recommendation request')
    available = {}
    seen = set()
    for row in options:
        if not isinstance(row, dict) or not isinstance(row.get('policy'), dict):
            raise ValueError('invalid option')
        name = row['policy'].get('model')
        if not isinstance(name, str) or not name.isprintable() or name in seen:
            raise ValueError('invalid or ambiguous model')
        seen.add(name)
        if _fits(request, row, now):
            available[name] = row
    if 'override' in request:
        name = request['override']
        if not isinstance(name, str) or name not in available:
            return dict(model=None, reason='override_refused')
        return dict(model=name, reason='user_override')
    default = request.get('default')
    if not isinstance(default, str) or default not in available:
        return dict(model=None, reason='default_unavailable')
    baseline = available[default]
    choices = []
    for name, row in available.items():
        n, wins = row.get('independent_tasks'), row.get('accepted')
        if (row.get('held_out') is not True or row.get('comparable') is not True
                or not _units(n) or not _units(wins) or not 0 <= wins <= n or not n):
            continue
        lower = quality_lower_bound(wins, n, len(options))
        if lower > floor and row['cost_units'] < baseline['cost_units']:
            choices.append((row['cost_units'], row['latency_ms'], name, lower))
    if not choices:
        return dict(model=default, reason='keep_default')
    cost, latency, name, bound = min(choices)
    return dict(model=name, reason='lower_cost_above_floor', quality_lower=bound,
                estimated_savings=baseline['cost_units'] - cost, estimated_latency_ms=latency)

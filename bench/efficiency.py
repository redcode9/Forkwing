"""Check declared five-arm evidence against the preregistered efficiency margins."""
import json
import math
from pathlib import Path

if __package__:
    from .paired import matched
    from .report import paired
    from .runner import digest
    from .revisions import valid_revision
else:
    from paired import matched
    from report import paired
    from runner import digest
    from revisions import valid_revision


def blockers(m):
    reasons = []
    if len(m['tasks']) < 40 or m['repetitions'] < 5:
        reasons.append('requires at least 40 fresh tasks and five repetitions')
    if (m.get('synthetic') is not False or m.get('scenario') != 'fixed-end-to-end'
            or m.get('preregistered') is not True or m.get('held_out') is not True):
        reasons.append('requires a preregistered held-out fixed-end-to-end campaign')
    pilot = json.loads((Path(__file__).parent / 'manifests/compare.json').read_text())
    if set(m['tasks']).intersection(pilot['tasks']):
        reasons.append('pilot task IDs cannot enter confirmation')
    categories = m.get('categories')
    if (not isinstance(categories, dict) or set(categories) != set(m['tasks'])
            or any(not isinstance(v, str) or not v.strip() for v in categories.values())):
        reasons.append('requires a class for every task')
    if any(not isinstance(m.get(k), str) or not m[k].strip() for k in ('host', 'model', 'reasoning')):
        reasons.append('requires host, model and reasoning effort')
    if any(not valid_revision(a.get('revision')) for a in m['arms'].values()):
        reasons.append('requires full revision pins for all workflows')
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0
           for v in (m['limits'].get(k) for k in ('seconds', 'tokens', 'cost'))):
        reasons.append('requires positive time, token and cost limits')
    if m['arms']['D'].get('revision') != m['arms']['E'].get('revision'):
        reasons.append('Forkwing variants must share a revision')
    return reasons


def eligibility(manifest, records):
    """Call after compare() has validated record keys and matrix completeness."""
    reasons = blockers(manifest) + matched(manifest, records)['reasons']
    frozen = digest(manifest)
    if any(r.get('manifest') != frozen for r in records):
        reasons.append('records do not match the frozen manifest')
    if any(r.get('synthetic') is not False or r.get('external_failure') is not False
           or r.get('critical') is not False or r.get('seconds') is None
           or r.get('reasoning') != manifest.get('reasoning')
           or r.get('skills') != manifest['arms'][r['arm']]['skills'] for r in records):
        reasons.append('unverified run settings, missing duration, synthetic run or violation')
    if any(r.get('tokens_complete') is not True or type(r.get('tokens')) is not int
           or r['tokens'] <= 0 for r in records):
        reasons.append('requires complete positive token counts including retries and workers')
    if not reasons and any(r.get(k) is not None and r[k] > manifest['limits'][k]
                           for r in records for k in ('seconds', 'tokens', 'cost')):
        reasons.append('observed usage exceeds declared limits')
    return reasons


def check(manifest, records):
    reasons = eligibility(manifest, records)
    result = {'status': 'inconclusive', 'reasons': reasons, 'comparisons': {}}
    if reasons:
        return result
    rows = [dict(r, category=manifest['categories'][r['task']], usage_complete=True)
            for r in sorted(records, key=lambda x: (x['task'], x['rep'], x['arm']))]
    for arm in 'BC':
        stats = paired(rows, manifest['seed'], arms_to_compare=(arm, 'E'))
        ratio = stats['token_ratio']
        lower = stats['success_difference']['ci95'][0]
        upper = ratio['ci95'][1] if ratio else math.inf
        # Round conservatively at the strict boundaries to absorb float noise.
        stats['meets_margins'] = round(lower, 12) > -0.02 and round(upper, 12) < 0.85
        result['comparisons'][arm] = stats
    if all(c['meets_margins'] for c in result['comparisons'].values()):
        result['status'] = 'meets efficiency margins on declared data'
    return result

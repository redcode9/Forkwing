"""Summarize the exploratory pilot and screen the size of a confirmation.

Written after 22 of 120 runs had been seen and before the rest. Every planned run
counts, including failures and timeouts. Nothing here can support a superiority claim.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random
from statistics import mean, median

from bench.compare import matrix
from bench.competitive import FIELDS, betting_bounds
from bench.local_pilot import MANIFEST, tool_calls
from bench.paired import analyze
from bench.runner import digest

SIZES = (40, 100, 300, 1000, 3000)


def skills(transcript):
    """Return the skills that any session of a run asked for by name."""
    found = set()
    for call in transcript['calls']:
        for name, arguments in tool_calls(call['body'].encode()):
            if name == 'skill':
                try:
                    found.add(str(json.loads(arguments)['name']))
                except (ValueError, KeyError, TypeError):
                    found.add('unreadable')
    return sorted(found)


def complete(rows, manifest=MANIFEST):
    keys = Counter((r['task'], r['rep'], r['arm']) for r in rows)
    if set(keys) != {tuple(x) for x in matrix(manifest)} or max(keys.values()) > 1:
        raise ValueError(f'expected every planned run once, found {len(rows)} records')
    if {r['manifest'] for r in rows} != {digest(manifest)}:
        raise ValueError('a record belongs to another manifest')


def summarize(rows):
    result = {}
    for arm in 'ABCDE':
        mine = [r for r in rows if r['arm'] == arm]
        times = sorted(r['seconds'] for r in mine)
        wins = sum(r['success'] for r in mine)
        known = all(r['tokens_complete'] for r in mine)
        tokens = sum(r['tokens'] for r in mine) if known else None
        result[arm] = dict(
            runs=len(mine), passed=wins, outcomes=dict(Counter(r['outcome'] for r in mine)),
            tokens=tokens, tokens_per_success=tokens / wins if known and wins else None,
            runs_with_known_tokens=sum(r['tokens_complete'] for r in mine),
            p50_seconds=median(times), p95_seconds=times[math.ceil(.95 * len(times)) - 1],
            conflicts=sum(r['conflict'] for r in mine), runs_with_workers=sum(r['workers'] > 0 for r in mine),
            runs_with_edits=sum(bool({'edit', 'write', 'apply_patch'} & set(r['tools'])) for r in mine),
            runs_with_a_skill=sum(bool(r['skills']) for r in mine),
            passed_by_task={t: sum(r['success'] for r in mine if r['task'] == t)
                            for t in dict.fromkeys(r['task'] for r in rows)})
    return result


def differences(rows, manifest=MANIFEST, samples=10000):
    """Reuse the paired analysis. The runner has already checked host, model and revisions."""
    # The native agent has no plugin. Its revision is the verified host binary.
    arms = {a: dict(v, revision=v['revision'] or manifest['host_digest']) for a, v in manifest['arms'].items()}
    filled = [dict(r, host=manifest['host'], model=manifest['model'], provenance=f'{r["task"]}-{r["rep"]}',
                   revision=arms[r['arm']]['revision']) for r in rows]
    return analyze(dict(manifest, arms=arms), filled, samples=samples)


def feasibility(rows, limits, sizes=SIZES, studies=200, seed=1081):
    """Treat each pilot task as one kind of repository and redraw larger studies.

    Eight tasks understate real variety, so the needed size is likely larger. Money
    is unknown here. Cost copies tokens, which assumes one price for every token.
    """
    if any(r['tokens'] is None for r in rows):
        return dict(status='unknown', reason='some runs have no complete token count')
    limits = dict(limits, cost=limits['tokens'])
    tasks = list(dict.fromkeys(r['task'] for r in rows))
    cells = {(t, a): {f: mean(float(r['tokens' if f == 'cost' else f]) for r in rows
                             if (r['task'], r['arm']) == (t, a)) for f in FIELDS} for t in tasks for a in 'BCE'}
    rng, result = random.Random(seed), {}
    seconds = sum(r['seconds'] for r in rows) / len(rows)
    for size in sizes:
        gates = {a: Counter() for a in 'BC'}
        joint = 0
        for _ in range(studies):
            draw = [rng.choice(tasks) for _ in range(size)]
            found = betting_bounds({a: {f: [cells[t, a][f] for t in draw] for f in FIELDS} for a in 'BCE'}, limits)
            for arm in 'BC':
                gates[arm].update(k for k, met in found[arm]['meets'].items() if met)
            joint += all(all(v['meets'].values()) for v in found.values())
        result[size] = dict(joint=joint / studies, model_hours=round(size * 25 * seconds / 3600, 1),
                            **{a: {k: gates[a][k] / studies for k in ('quality', 'latency', 'conflicts', 'tokens', 'cost')}
                               for a in 'BC'})
    return dict(status='screened', studies=studies, seed=seed, sizes=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='folder with runs.jsonl and the private transcripts')
    args = parser.parse_args()
    rows = [json.loads(line) for line in (args.output / 'runs.jsonl').read_text().splitlines()]
    complete(rows)
    for row in rows:
        path = args.output / '{task}-{rep}-{arm}.json'.format(**row)
        row['skills'] = skills(json.loads(path.read_text()))
    print(json.dumps(dict(arms=summarize(rows), paired=differences(rows),
                          feasibility=feasibility(rows, MANIFEST['limits'])), indent=1, allow_nan=False))


if __name__ == '__main__':
    main()

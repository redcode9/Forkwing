"""Compare how many tickets each workflow leaves broken. Rules: docs/broken-results.md.

python3.11 -m bench.broken_results RUNS.jsonl
"""
import argparse
import json
from collections import Counter
from math import comb
from pathlib import Path

NAMES = dict(without='Agent alone', checked='Agent told to check', named='Forkwing', superpowers='Superpowers')


def chance(better, worse):
    """One-sided sign test: how likely are at least this many wins if both were equal?"""
    n = better + worse
    return sum(comb(n, k) for k in range(better, n + 1)) / 2 ** n


def compare(rows, first, second):
    """Tickets that only `second` left broken (a win for `first`), the reverse, and the chance."""
    broken = {mode: {ticket: any(state.values()) for r in rows if r['mode'] == mode for ticket, state in r['left'].items()}
              for mode in (first, second)}
    if set(broken[first]) != set(broken[second]):
        raise SystemExit(f'{first} and {second} did not get the same tickets')
    wins = Counter((broken[second][t], broken[first][t]) for t in broken[first])
    return wins[True, False], wins[False, True], chance(wins[True, False], wins[False, True])


def summary(rows):
    table = {}
    for mode in NAMES:
        mine = [r for r in rows if r['mode'] == mode]
        if mine:
            table[mode] = dict(tickets=sum(len(r['left']) for r in mine), solved=sum(r['solved'] for r in mine),
                               broken=sum(any(s.values()) for r in mine for s in r['left'].values()),
                               minutes=round(sum(r['seconds'] for r in mine) / 60, 1), usd=round(sum(r['usd'] or 0 for r in mine), 2))
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path)
    rows = [json.loads(line) for line in parser.parse_args().runs.read_text(encoding='utf-8').splitlines()]
    for mode, values in summary(rows).items():
        print(NAMES[mode], values)
    for other in ('without', 'checked', 'superpowers'):
        better, worse, p = compare(rows, 'named', other)
        print(f'Forkwing against {NAMES[other]}: better on {better}, worse on {worse}, chance {p:.3f}')


if __name__ == '__main__':
    main()

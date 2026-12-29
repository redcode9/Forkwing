"""Can a small model do every ticket first, if a strong lead checks it? Rules: docs/tests/small-first.md.

python3.11 -m bench.small_first --clones CLONES --venvs VENVS --tasks TASKS --folder PRIVATE --previous SKILL --hide FOLDER... [--output ROWS.jsonl]
"""
import json

from bench import small_agents
from bench.backlog_check import REQUEST
from bench.small_agents import total
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/small-first.json').read_text())
CHEAP = REQUEST + PLAN['request']
MODES = dict(strong=('Opus alone', 'without', PLAN['strong']), told=('Opus alone, asked for low cost', 'without', PLAN['strong'], CHEAP),
             first=('Forkwing, new text, asked for low cost', 'named', PLAN['strong'], CHEAP), weak=('Haiku alone', 'without', PLAN['weak']),
             both=('Forkwing 1.8.10, all Haiku', 'previous', PLAN['weak']))


def verdicts(rows):
    strong, told, first, weak, both = (total(rows, m) for m in ('strong', 'told', 'first', 'weak', 'both'))

    def worse(a, b):
        return a['solved'] <= b['solved'] - 2 or a['clean'] <= b['clean'] - 2
    return dict(half_the_price=not worse(first, strong) and first['usd'] <= .5 * strong['usd'],
                better_than_asking=worse(told, first) or (not worse(first, told) and first['usd'] <= .75 * told['usd']),
                small_model_is_enough=not worse(weak, first), all_small_is_enough=not worse(both, first))


if __name__ == '__main__':
    small_agents.main(PLAN, MODES, verdicts, __doc__)

"""Measure how often a local model loads the Forkwing skill without being told to.

The tasks are for development only. They never enter the pilot or a confirmation.
Rule fixed before the first run: prefer the variant with the most sessions that load
the skill. Break ties by passing checks, then by the smaller change to a project.
Adopt it only if at least as many checks pass as with the current text.
"""
import argparse
import json
from pathlib import Path
import random

from bench.common_host import run
from bench.local_pilot import MANIFEST, candidate, model, prepare, record, score, tool_calls, verify
from bench.workflows import ROOT

TASKS = json.loads((ROOT / 'bench/fixtures/activation_tasks.json').read_text())
DIRECT = ('Use before you change, fix, add or review code in this project, even for a one-line fix or a request '
          'that does not name a file. Finds the right file, checks the edit and coordinates subagents.')
NOTE = 'Before changing code, load the forkwing skill with the skill tool.\n'
# Name: (skill description or None for the current one, project note)
VARIANTS = {'current': (None, ''), 'direct': (DIRECT, ''), 'note': (None, NOTE), 'both': (DIRECT, NOTE)}


def customize(variant):
    description, note = VARIANTS[variant]

    def change(project):
        if description:
            path = project / '.opencode/skills/forkwing/SKILL.md'
            path.write_text(describe(path.read_text(), description))
        if note:
            (project / 'AGENTS.md').write_text(note)
    return change


def describe(text, description):
    lines = text.split('\n')
    at = next(i for i, line in enumerate(lines) if line.startswith('description: '))
    lines[at] = 'description: ' + description
    return '\n'.join(lines)


def loaded(calls):
    """True if a session asked for the skill by name. Listing it does not count."""
    for call in calls:
        for name, arguments in tool_calls(call.get('body', b'')):
            if name == 'skill' and 'forkwing' in arguments:
                return True
    return False


def summary(rows):
    result = {}
    for variant in VARIANTS:
        mine = [r for r in rows if r['variant'] == variant]
        tokens = [r['tokens'] for r in mine]
        result[variant] = dict(runs=len(mine), loaded=sum(r['loaded'] for r in mine),
                               passed=sum(r['success'] for r in mine),
                               mean_tokens=round(sum(tokens) / len(tokens)) if tokens and None not in tokens else None,
                               mean_seconds=round(sum(r['seconds'] for r in mine) / len(mine), 1) if mine else None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('opencode', 'rg', 'host-deps', 'server', 'weights', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--repetitions', type=int, default=2)
    args = parser.parse_args()
    for path, key in ((args.opencode, 'host_digest'), (args.server, 'server_digest'), (args.weights, 'model_digest')):
        verify(path, MANIFEST[key])
    plan = [(t, r, v) for t in TASKS for r in range(args.repetitions) for v in VARIANTS]
    random.Random(4242).shuffle(plan)
    rows = []
    with args.output.open('x') as stream:
        for task, rep, variant in plan:
            case = TASKS[task]
            with model(args.server, args.weights) as ask:
                raw = run('E', case['prompt'], binary=args.opencode, rg=args.rg, sources={}, files=case['base'],
                          host_deps=args.host_deps, customize=customize(variant),
                          forward=lambda r: ask('POST', '/v1/chat/completions', json.dumps(prepare(r, task, rep))),
                          model=dict(limit=dict(context=MANIFEST['context'], output=MANIFEST['output'])),
                          limit=MANIFEST['limits']['calls'], timeout=MANIFEST['limits']['seconds'],
                          inspect=candidate(case['base']))
            row = dict(task=task, rep=rep, variant=variant, loaded=loaded(raw['calls']),
                       **record(raw, score(case['base'], raw['result']['files'], case['check'])))
            rows.append(row)
            print(json.dumps(row), file=stream, flush=True)
            print(task, rep, variant, row['loaded'], row['outcome'], row['tokens'], row['seconds'], flush=True)
    print(json.dumps(summary(rows), indent=1))


if __name__ == '__main__':
    main()

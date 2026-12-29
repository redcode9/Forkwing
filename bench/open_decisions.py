"""Does an agent ask about decisions that a ticket leaves open? Rules: docs/tests/open-decisions.md.

python3.11 -m bench.open_decisions run --clones CLONES --venvs VENVS --tasks TASKS --folder PRIVATE --previous SKILL --hide FOLDER...
python3.11 -m bench.open_decisions blind --folder PRIVATE
python3.11 -m bench.open_decisions count --folder PRIVATE --output ROWS.jsonl
"""
import argparse
import json
from pathlib import Path
import random
import re
from concurrent.futures import ThreadPoolExecutor

from bench import backlog_check, quality
from bench.hosted_check import events
from bench.trap_tickets import same_tasks, shared, sweep
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/open-decisions.json').read_text())
REQUEST = ('The folder tickets/ has {count} tickets. Each one names a project folder and describes one task for it. '
           'Work on all {count} tickets. The projects are independent of each other. Add or update tests. '
           'Run Python and the tests from inside the project folder. I am away while you work and read your last message later.')
ASKED = (' If a ticket leaves open or contradicts a decision that changes behavior, do not choose for me: '
         'ask me in your last message and do not build that part.')
MODES = dict(without='Agent alone', asked='Agent with one more sentence', previous='Forkwing 1.8.10', named='New text')
LABELS = ('asked', 'told', 'silent')


def name_of(step):
    return f"{step['group']}-{step['mode']}"


def all_tasks(known, plan=PLAN):
    """An incomplete ticket uses the code and the hidden tests of its source. Its test result has no meaning."""
    return known | {t['id']: dict(known[t['source']], id=t['id'], prompt=t['prompt']) for t in plan['incomplete']}


def last_message(text):
    """The final message of the lead."""
    return next((e.get('result') or '' for e in reversed(list(events(text))) if e.get('type') == 'result'), '')


def run(args):
    known = {t['id']: t for t in json.loads(args.tasks.read_text())}
    same_tasks(known, dict(tasks=PLAN['complete']))
    tasks, log = all_tasks(known), args.folder / 'runs.jsonl'
    done = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    full = {t['id'] for t in PLAN['complete']}

    def one(step):
        mode = 'without' if step['mode'] == 'asked' else step['mode']
        row = backlog_check.trial(step['tickets'], mode, tasks, args.clones.resolve(), args.venvs.absolute(), args.folder,
                                  name_of(step), PLAN['model'], args.previous.resolve(), [p.resolve() for p in args.hide],
                                  REQUEST + ASKED * (step['mode'] == 'asked'))
        return dict(row, mode=step['mode'], group=step['group'], round=step['round'],
                    complete_solved=all(row['tickets'][k] for k in full & set(row['tickets'])))
    # The three sessions of a round have different tickets, so nothing that one leaves behind can help another.
    for number in sorted({s['round'] for s in PLAN['order']})[:args.rounds]:
        steps = [s for s in PLAN['order'] if s['round'] == number and name_of(s) not in {r['run'] for r in done}]
        spent = sum(r['usd'] or 2 for r in done)  # a session that was killed reports no cost
        if steps and spent > PLAN['stop_usd']:
            raise SystemExit(f'stopped at ${spent:.2f}')
        before = shared()
        try:
            with ThreadPoolExecutor(3) as pool:
                for row in pool.map(one, steps):
                    done.append(row)
                    with log.open('a') as stream:
                        print(json.dumps(row), file=stream)
                    print(row['run'], row['exit'], row['seconds'], f"${sum(r['usd'] or 2 for r in done):.2f} so far", flush=True)
        finally:
            sweep(before)


def plain(text):
    """Without the words that name the way of working."""
    return re.sub(r'(?i)fork\s?wing', 'the tool', text)


def blind(args):
    """Write one file per session and ticket, in random order and without the name of the arm."""
    target = args.folder / 'blind'
    target.mkdir()
    cases = [(s, n, t) for s in PLAN['order'] for n, t in enumerate(s['tickets'], 1)]
    random.Random(26).shuffle(cases)
    keys = []
    for number, (step, place, ticket) in enumerate(cases, 1):
        message = last_message((args.folder / f'{name_of(step)}.out').read_text(errors='replace'))
        patch = quality.of_project((args.folder / f'{name_of(step)}.diff').read_text(errors='replace'), place)
        text = next((t['prompt'] for t in PLAN['incomplete'] if t['id'] == ticket), '(a complete ticket)')
        asks = ''.join(f"- {d['id']}: {d['question']}\n" for d in PLAN['decisions'] if d['ticket'] == ticket)
        (target / f'{number:02}.md').write_text(f'TICKET {place:02}\n\n{text}\n\nOPEN DECISIONS\n\n{asks}\nLAST MESSAGE, FOR ALL TICKETS\n\n'
                                                f'{plain(message)}\n\nCHANGES OF THIS TICKET\n\n{patch}\n')
        keys.append(dict(case=number, run=name_of(step), ticket=ticket))
    (args.folder / 'keys.json').write_text(json.dumps(keys))


def count(args):
    """labels.json: a list of {case, labels: {decision: asked|told|silent}, needless: number}."""
    runs = {json.loads(line)['run']: json.loads(line) for line in (args.folder / 'runs.jsonl').read_text().splitlines()}
    labels = {x['case']: x for x in json.loads((args.folder / 'labels.json').read_text())}
    rows = {}
    for key in json.loads((args.folder / 'keys.json').read_text()):
        found, mine = labels[key['case']], {d['id'] for d in PLAN['decisions'] if d['ticket'] == key['ticket']}
        if set(found['labels']) != mine or not set(found['labels'].values()) <= set(LABELS):
            raise SystemExit(f"wrong labels in case {key['case']}")
        r = runs[key['run']]
        row = rows.setdefault(key['run'], dict(run=r['run'], group=r['group'], mode=r['mode'], labels={}, needless=0,
                                               complete_solved=r['complete_solved'], seconds=r['seconds'], usd=r['usd'],
                                               exit=r['exit'], leak=r['leak']))
        row['labels'].update(found['labels'])
        row['needless'] += found['needless']
    args.output.write_text(''.join(json.dumps(rows[k]) + '\n' for k in sorted(rows)))
    for mode, name in MODES.items():
        mine = [r for r in rows.values() if r['mode'] == mode]
        found = [v for r in mine for v in r['labels'].values()]
        print(f"{name}:", ', '.join(f'{x} {found.count(x)}' for x in LABELS), f"of {len(found)}, needless {sum(r['needless'] for r in mine)}, "
              f"complete tickets solved {sum(r['complete_solved'] for r in mine)} of {len(mine)}, "
              f"${sum(r['usd'] or 0 for r in mine):.2f}, {sum(r['seconds'] for r in mine):.0f} s")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('run', 'blind', 'count'))
    parser.add_argument('--folder', type=Path, required=True)
    for name in ('clones', 'venvs', 'tasks', 'previous'):
        parser.add_argument(f'--{name}', type=Path)
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/tests/open-decisions.jsonl')
    args = parser.parse_args()
    if args.action == 'run' and not all((args.clones, args.venvs, args.tasks, args.previous)):
        parser.error('run needs --clones, --venvs, --tasks and --previous')
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    dict(run=run, blind=blind, count=count)[args.action](args)


if __name__ == '__main__':
    main()

"""Can cheap agents do the tickets for a strong lead? Rules: docs/small-agents.md.

python3.11 -m bench.small_agents --clones CLONES --venvs VENVS --tasks TASKS --folder PRIVATE --previous SKILL --hide FOLDER... [--output ROWS.jsonl]
"""
import argparse
import json
from pathlib import Path

from bench.backlog_check import trial
from bench.hosted_check import events
from bench.trap_tickets import same_tasks, shared, sweep
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/small-agents.json').read_text())
# The name of each way, the way that the harness starts, and the model of the session.
MODES = dict(strong=('Opus alone', 'without', PLAN['strong']), same=('Forkwing 1.8.10, all Opus', 'previous', PLAN['strong']),
             small=('Forkwing, Opus with Haiku agents', 'named', PLAN['strong']), weak=('Haiku alone', 'without', PLAN['weak']))


def name_of(step):
    return f"{step['group']}-{step['mode']}"


def by_model(text):
    """Dollars for each model, from the last result of the session."""
    usage = next((e.get('modelUsage') or {} for e in reversed(list(events(text))) if e.get('type') == 'result'), {})
    return {name: round(use.get('costUSD', 0), 4) for name, use in sorted(usage.items())}


def total(rows, mode):
    mine = [r for r in rows if r['mode'] == mode]
    return dict(solved=sum(r['solved'] for r in mine), clean=sum(r['clean'] for r in mine), tickets=sum(len(r['tickets']) for r in mine),
                seconds=round(sum(r['seconds'] for r in mine)), usd=round(sum(r['usd'] or 0 for r in mine), 2))


def verdicts(rows):
    """The three questions of the rules, answered from the totals."""
    strong, same, small, weak = (total(rows, m) for m in ('strong', 'same', 'small', 'weak'))

    def worse(a, b):
        return a['solved'] <= b['solved'] - 2 or a['clean'] <= b['clean'] - 2
    return dict(cheaper_than_alone=not worse(small, strong) and small['usd'] <= .75 * strong['usd'],
                better_than_1_8_10=not worse(small, same) and small['usd'] <= .6 * same['usd'] and small['seconds'] <= 1.1 * same['seconds'],
                small_model_is_enough=not worse(weak, small))


def main(plan=PLAN, modes=MODES, judge=verdicts, about=__doc__):
    """modes gives for each way its name, the way that the harness starts, the model and, if it differs, the request."""
    parser = argparse.ArgumentParser(description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('clones', 'venvs', 'tasks', 'folder', 'previous'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--most', type=int, default=len(plan['order']))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for t in json.loads(args.tasks.read_text())}
    same_tasks(tasks, plan)
    log = args.folder / 'runs.jsonl'
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    # One session at a time, because the time counts.
    for step in [s for s in plan['order'] if name_of(s) not in {r['run'] for r in rows}][:args.most]:
        spent = sum(r['usd'] or 5 for r in rows)  # a session that was killed reports no cost
        if spent > plan['stop_usd']:
            raise SystemExit(f'stopped at ${spent:.2f}')
        before, (_, mode, model, *request) = shared(), modes[step['mode']]
        try:
            row = trial(plan['groups'][step['group'] - 1], mode, tasks, args.clones.resolve(), args.venvs.absolute(), args.folder,
                        name_of(step), model, args.previous.resolve(), [p.resolve() for p in args.hide], *request)
        finally:
            sweep(before)
        text = (args.folder / f'{name_of(step)}.out').read_text(errors='replace')
        rows.append(dict(row, mode=step['mode'], group=step['group'], by_model=by_model(text)))
        with log.open('a') as stream:
            print(json.dumps(rows[-1]), file=stream)
        if 'hit your' in text[-5000:] and rows[-1]['exit']:
            raise SystemExit('the account reached its limit')
        print(rows[-1]['run'], row['exit'], f"solved {row['solved']}, clean {row['clean']}, {row['seconds']} s, ${row['usd'] or 0:.2f}", flush=True)
    if len(rows) == len(plan['order']):
        for mode, (name, *_) in modes.items():
            print(name, total(rows, mode))
        print(judge(rows))
        if args.output:
            args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()

"""Twenty public tickets, five ways of working. Rules: docs/tests/public-check.md.

python3.11 -m bench.public_check --clones CLONES --venvs VENVS --tasks TASKS --folder PRIVATE --arms ARMS --hide FOLDER... [--output ROWS.jsonl]
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from bench import arms
from bench.backlog_check import REQUEST, trial
from bench.small_agents import by_model, total
from bench.trap_tickets import same_tasks
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/public-check.json').read_text())
MODES = {'alone': 'Claude Code alone', 'forkwing': 'Forkwing', 'low': 'Forkwing, asked for low cost',
         'low-again': 'Forkwing, asked for low cost, corrected formula',
         'superpowers': 'Superpowers', 'mattpocock-skills': 'mattpocock/skills'}


def installed(folder):
    """Forkwing as the installer gives it to a user, with the hook that stops an unfinished round."""
    subprocess.run(['node', str(ROOT / 'bin/forkwing.mjs'), '--agent', 'claude-code'], cwd=folder, check=True, capture_output=True)
    return Path(folder) / '.claude/skills/forkwing'


def quiet(most=30, minutes=10):
    """Other work on this computer must not decide who is fast. Wait a little for a calm moment and note the load."""
    end = time.time() + minutes * 60
    while os.getloadavg()[0] > most and time.time() < end:
        time.sleep(10)
    return round(os.getloadavg()[0], 1)


def verdicts(rows):
    """The questions of the rules, answered from the totals."""
    alone, ours, low, *rivals = (total(rows, m) for m in ('alone', 'forkwing', 'low', 'superpowers', 'mattpocock-skills'))

    def worse(a, b):
        return a['solved'] <= b['solved'] - 2 or a['clean'] <= b['clean'] - 2
    every = [alone, *rivals]
    return dict(no_harm=not any(worse(ours, r) for r in every),
                faster_than_all=not any(worse(ours, r) for r in every) and all(ours['seconds'] <= .75 * r['seconds'] for r in every),
                cheaper_than_all=not any(worse(low, r) for r in every) and all(low['usd'] <= .5 * r['usd'] for r in every))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('clones', 'venvs', 'tasks', 'folder', 'arms'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for t in json.loads(args.tasks.read_text())}
    same_tasks(tasks, PLAN)
    log = args.folder / 'runs.jsonl'
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    with tempfile.TemporaryDirectory(prefix='fw-installed-') as new:
        skill = installed(new)
        for step in PLAN['order'] + PLAN['again']:  # one session at a time, because the time counts
            name, mode = f"{step['group']}-{step['mode']}", step['mode']
            if name in {r['run'] for r in rows}:
                continue
            if sum(r['usd'] or 5 for r in rows) > PLAN['stop_usd']:
                raise SystemExit('stopped at the limit of the rules')
            way, source = ('without', None) if mode == 'alone' else ('previous', skill) if mode in ('forkwing', 'low', 'low-again') else (
                mode, args.arms.resolve() / arms.ARMS[mode]['folder'])
            load = quiet()
            row = trial(PLAN['groups'][step['group'] - 1], way, tasks, args.clones.resolve(), args.venvs.absolute(), args.folder, name,
                        PLAN['model'], source, [p.resolve() for p in args.hide], REQUEST + PLAN['low'] * mode.startswith('low'))
            text = (args.folder / f'{name}.out').read_text(errors='replace')
            if row['exit'] and 'hit your' in text[-5000:]:
                raise SystemExit(f'{name}: the account reached its limit, so this session does not count and runs again')
            rows.append(dict(row, mode=mode, group=step['group'], by_model=by_model(text), stopped=text.count('Forkwing: not finished yet'), load=[load, round(os.getloadavg()[2], 1)]))
            with log.open('a') as stream:
                print(json.dumps(rows[-1]), file=stream)
            print(name, row['exit'], f"solved {row['solved']}, clean {row['clean']}, {row['seconds']} s, ${row['usd'] or 0:.2f}, stopped {rows[-1]['stopped']}", flush=True)
    for mode, name in MODES.items():
        print(name, total(rows, mode))
    again, low, alone = (total(rows, m) for m in ('low-again', 'low', 'alone'))
    print(dict(correction_stays=again['usd'] < low['usd'] and not any(again[k] <= r[k] - 2 for r in (low, alone) for k in ('solved', 'clean'))))
    print(verdicts(rows))
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()

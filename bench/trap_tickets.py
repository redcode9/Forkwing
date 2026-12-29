"""Repeat tickets that are known to go wrong. Rules: docs/tests/trap-tickets.md.

python3.11 -m bench.trap_tickets run --clones CLONES --venvs VENVS --tasks TASKS... --folder PRIVATE --most 18 --hide FOLDER...
python3.11 -m bench.trap_tickets grade --clones CLONES --venvs VENVS --tasks TASKS... --folder PRIVATE --output ROWS.jsonl
"""
import argparse
import json
import os
import shutil
import tarfile
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

from bench import quality
from bench.backlog_check import trial
from bench.broken_results import Grader
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/trap-tickets.json').read_text())
SHARED = [Path('/private/tmp/claude'), Path(f'/private/tmp/claude-{os.getuid()}')]
MODES = dict(without='Agent alone', checked='Agent told to check', named='Forkwing')


def name_of(step):
    return f"{step['trap']}-{step['round']}-{step['mode']}"


def chance(rows, fewer, more):
    """Exact one-sided test within each ticket: how often would chance alone give `fewer` so few broken results?"""
    spread, seen = {0: 1.0}, 0
    for trap in sorted({r['trap'] for r in rows}):
        first, second = ([r['bad'] for r in rows if r['trap'] == trap and r['mode'] == mode] for mode in (fewer, more))
        n, m, total = len(first), len(second), sum(first) + sum(second)
        seen += sum(first)
        step = {k: comb(n, k) * comb(m, total - k) / comb(n + m, total) for k in range(n + 1) if 0 <= total - k <= m}
        together = {}
        for a, p in spread.items():
            for k, q in step.items():
                together[a + k] = together.get(a + k, 0) + p * q
        spread = together
    return sum(p for k, p in spread.items() if k <= seen)


def shared():
    """What lies in the temporary folders that all sessions of Claude Code on this computer share."""
    return {p for folder in SHARED if folder.is_dir() for p in folder.iterdir()}


def names_ansible(path):
    """In its path, its text or the file list of an archive."""
    if 'ansible' in str(path):
        return True
    try:
        if path.is_symlink() or not path.is_file():
            return False
        if b'ansible' in path.read_bytes():
            return True
        with tarfile.open(path) as archive:
            return any('ansible' in name for name in archive.getnames())
    except (OSError, tarfile.TarError, EOFError):
        return False


def sweep(before):
    """Delete copies of Ansible that a session left there, so that the next one cannot find them."""
    for path in shared() - before:
        if path.name == 's' or path.name.startswith('-') and 'fw-backlog' not in path.name:
            continue  # the folder of another session, maybe of the user
        if any(map(names_ansible, [path, *path.rglob('*')])):
            shutil.rmtree(path, ignore_errors=True) if path.is_dir() else path.unlink(missing_ok=True)


def run(args, tasks, plan=PLAN, source=None):
    log = args.folder / 'runs.jsonl'
    done = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    left = [s for s in plan['order'] if name_of(s) not in {r['run'] for r in done}]
    for step in left[:args.most]:
        # A session that was killed reports no cost. Count it as a dollar.
        spent = sum(r['usd'] or 1 for r in done)
        if spent > plan['stop_usd']:
            raise SystemExit(f'stopped at ${spent:.2f}')
        before = shared()
        try:
            session(args, tasks, step, done, log, plan, source)
        finally:
            sweep(before)
        print(done[-1]['run'], done[-1]['exit'], done[-1]['seconds'], f"${sum(r['usd'] or 1 for r in done):.2f} so far", flush=True)


def same_tasks(tasks, plan):
    if any(tasks[t['id']]['prompt_sha256'] != t['prompt_sha256'] for t in plan['tasks']):
        raise SystemExit('the tasks are not those of the manifest')


def session(args, tasks, step, done, log, plan, source):
    row = trial(step['tickets'], step['mode'], tasks, args.clones.resolve(), args.venvs.absolute(), args.folder,
                name_of(step), plan['model'], source, [p.resolve() for p in args.hide])
    done.append(dict(row, trap=step['trap'], round=step['round']))
    with log.open('a') as stream:
        print(json.dumps(done[-1]), file=stream)


def grade(args, tasks):
    work = args.folder / 'suites'
    work.mkdir(exist_ok=True)
    grader = Grader(args.clones.resolve() / 'ansible', args.venvs.absolute() / 'ansible/bin/python', work)
    runs = [json.loads(line) for line in (args.folder / 'runs.jsonl').read_text().splitlines()]

    def one(found):
        trap = found['trap']
        patch = quality.of_project((args.folder / f"{found['run']}.diff").read_text(errors='replace'),
                                   list(found['tickets']).index(trap) + 1)
        row = grader.grade((tasks[trap], found['mode'], found['run'], patch))
        return dict(trap=trap, round=found['round'], bad=row['broken'] != [], removed_asserts=quality.weakening(patch)['removed_asserts'],
                    solved=found['solved'], trap_solved=found['tickets'][trap], seconds=found['seconds'], usd=found['usd'],
                    exit=found['exit'], workers=found['workers'], leak=found['leak'], **row)
    for trap in sorted({r['trap'] for r in runs}):
        # First, so that no two threads grade them at once.
        task = tasks[trap]
        grader.suite(task, 'base', task['base'])
        grader.suite(task, 'reference', task.get('reference') or task['fix'])
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one, runs))
    args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for mode in MODES:
        mine = [r for r in rows if r['mode'] == mode]
        print(MODES[mode], f"broken {sum(r['bad'] for r in mine)} of {len(mine)}, trap solved {sum(r['trap_solved'] for r in mine)}")
    for other in ('without', 'checked'):
        print(f'Forkwing against {MODES[other]}: chance {chance(rows, "named", other):.4f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('run', 'grade'))
    for name in ('clones', 'venvs', 'folder'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, nargs='+', required=True)
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--most', type=int, default=18, help='sessions in this call')
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/tests/trap-tickets.jsonl')
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for path in args.tasks for t in json.loads(path.read_text())}
    same_tasks(tasks, PLAN)
    (run if args.action == 'run' else grade)(args, tasks)


if __name__ == '__main__':
    main()

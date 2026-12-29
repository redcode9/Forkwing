"""The same wish of a user, built from an empty folder in several ways. Rules: docs/tests/showcase.md.

python3.11 -m bench.showcase game --folder PRIVATE --arms CHECKOUTS --hide FOLDER... [--most N]
python3.11 -m bench.showcase CASE --plan look --only before --before OLD_SKILL --folder ...    (rules: docs/tests/look.md)

While a session works, every change of its files is copied with its time, so that a video can show how the result grows."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from bench import arms
from bench.backlog_check import add_skill, commit
from bench.hosted_check import CALLS, events, parse
from bench.real_bugs import agent_command
from bench.workflows import ROOT

PLANS = {name: json.loads((ROOT / f'bench/manifests/{name}.json').read_text()) for name in ('showcase', 'look', 'programs', 'everyday', 'practical', 'daily', 'home', 'work', 'leisure', 'office', 'family', 'trade', 'clubs', 'services')}
PLAN = PLANS['showcase']
SKIP = {'.git', '.claude', '.look', 'node_modules', '__pycache__'}


def state(work):
    """Name, size and time of every file that belongs to the result."""
    found = {}
    for folder, names, files in os.walk(work):
        names[:] = [n for n in names if n not in SKIP]
        for name in files:
            path = Path(folder, name)
            try:
                info = path.lstat()
            except FileNotFoundError:  # written and removed again
                continue
            found[str(path.relative_to(work))] = info.st_size, info.st_mtime_ns
    return found


def keep(work, target):
    """Copy the present files. One that disappears meanwhile or may not be read is left out."""
    for name in state(work):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(work / name, target / name, follow_symlinks=False)
        except (FileNotFoundError, PermissionError):
            pass


def session(case, mode, checkouts, private, hide=(), plan=PLAN, before=None):
    name = f'{case}-{mode}'
    steps = private / name
    shutil.rmtree(steps, ignore_errors=True)
    steps.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='showcase-') as folder:
        work, own = Path(folder).resolve() / ('night-fox' if case == 'game' else case), Path(folder).resolve() / 'state'
        work.mkdir()
        own.mkdir()
        if mode in ('named', 'before'):
            add_skill(work, before if mode == 'before' else None)
        for path, text in plan['cases'][case].get('files', {}).items():
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text(text)
        (work / '.gitkeep').touch()  # an empty folder has nothing to commit
        commit(work)
        arm = arms.ARMS.get(mode, {})
        plugin = arms.prepare(mode, checkouts / arm['folder'], Path(folder).resolve() / 'plugin') if arm else None
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_TMPDIR=str(own))
        prompt = (CALLS['claude'] if mode in ('named', 'before') else arm.get('prefix', '')) + plan['cases'][case]['prompt']
        command = agent_command('claude', prompt, plan['model'], (private.resolve(), checkouts.resolve(), *hide), plugin)
        command[command.index('--max-budget-usd') + 1] = str(plan['limits']['usd'])
        started, last, ended = time.monotonic(), state(work), None
        with (private / f'{name}.out').open('w') as out, (private / f'{name}.err').open('w') as err:
            process = subprocess.Popen(command, cwd=work, env=arms.environment(mode, own, env), stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err, start_new_session=True)
            while ended is None:
                try:
                    ended = process.wait(2)
                except subprocess.TimeoutExpired:
                    if time.monotonic() - started > plan['limits']['seconds']:
                        ended = 'timeout'
                if (now := state(work)) != last:
                    last = now
                    keep(work, steps / f'{time.monotonic() - started:06.0f}')
            seconds = round(time.monotonic() - started, 1)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            process.wait()
        keep(work, steps / 'final')
    text = (private / f'{name}.out').read_text(errors='replace')
    row = parse('claude', text)
    row['skills'] = len(row['skills'] or [])
    row['denied'] = sum(len(e.get('permission_denials') or []) for e in events(text) if e.get('type') == 'result')
    return dict(case=case, mode=mode, exit=ended, seconds=seconds, arm_commit=arm.get('commit'), files=len(state(steps / 'final')), **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('case', choices=[c for plan in PLANS.values() for c in plan['cases']])
    parser.add_argument('--plan', choices=PLANS, default='showcase')
    parser.add_argument('--only', help='one way, so that two can run at the same time')
    parser.add_argument('--before', type=Path, help='skill folder of the older version')
    parser.add_argument('--folder', type=Path, required=True, help='private folder for the results')
    parser.add_argument('--arms', type=Path, required=True, help='folder with the checkouts of the other workflows')
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--most', type=int, default=4)
    args = parser.parse_args()
    plan = PLANS[args.plan]
    if (args.only == 'before') != bool(args.before):
        parser.error('--only before and --before belong together')
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = args.folder / 'runs.jsonl'
    done = {(r['case'], r['mode']) for r in map(json.loads, log.read_text().splitlines())} if log.exists() else set()
    for mode in [m for m in plan['cases'][args.case]['order'] if (args.case, m) not in done and args.only in (None, m)][:args.most]:
        row = session(args.case, mode, args.arms, args.folder, [p.resolve() for p in args.hide], plan, args.before)
        with log.open('a') as stream:
            print(json.dumps(row), file=stream)
        print(mode, row['exit'], f"{row['seconds']} s, ${row['usd'] or 0:.2f}, {row['workers']} agents, {row['files']} files", flush=True)
        if row['exit'] and 'hit your' in (args.folder / f'{args.case}-{mode}.out').read_text(errors='replace')[-5000:]:
            raise SystemExit('the account reached its limit')


if __name__ == '__main__':
    main()

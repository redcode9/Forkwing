"""One session, many tickets: does splitting the work help?

Each ticket is a task from real_bugs.py with its own project folder. The hidden tests of
every ticket score it alone. The setup is artificial, but the tickets and tests are real.
"""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import tempfile
import time

from bench import real_bugs
from bench.hosted_check import FOLDERS, HELPERS, events, parse
from bench.real_bugs import CALLS, MODES, PROMPT, agent_command, export, put_tests, run_tests, verdict
from bench.workflows import ROOT

LIMITS = dict(seconds=5400, usd=12)
REQUEST = ('The folder tickets/ has {count} tickets. Each one names a project folder and describes one task for it. '
           'Complete all {count} tickets. The projects are independent of each other. Add or update tests. '
           'Run Python and the tests from inside the project folder. I cannot answer questions while you work.')


def bundles(tasks, size, seed):
    """Split all tasks into random bundles. Every task appears once."""
    ids = sorted(tasks)
    random.Random(seed).shuffle(ids)
    return [ids[i:i + size] for i in range(0, len(ids) - size + 1, size)]


def ticket(number, task):
    head = PROMPT.replace('issue', 'task').strip()
    return f'# Ticket {number:02}\n\nProject folder: `project-{number:02}`\n\n' + task['prompt'].removeprefix(head).strip() + '\n'


def prepare(work, ids, tasks, clones):
    """Give each ticket its own project folder."""
    (work / 'tickets').mkdir(parents=True)
    for number, key in enumerate(ids, 1):
        export(clones / 'ansible', tasks[key]['base'], work / f'project-{number:02}')
        (work / f'tickets/{number:02}.md').write_text(ticket(number, tasks[key]))


def add_skill(work):
    shutil.copytree(ROOT / 'skills/forkwing', work / FOLDERS['claude'],
                    ignore=shutil.ignore_patterns('__pycache__', *HELPERS))


def commit(work):
    for args in (['init', '-q'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
        subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'gc.auto=0',
                        '-c', 'user.email=x@example.org', *args], cwd=work, check=True)


def environment(python):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH='lib:test/lib',
               PATH=f'{python.parent}:{env["PATH"]}')
    return env


def bounded(prompt, model, hidden, plugin):
    command = agent_command('claude', prompt, model, hidden, plugin)
    command[command.index('--max-budget-usd') + 1] = str(LIMITS['usd'])
    return command


def score(work, ids, tasks, clones, python):
    """Run the hidden tests of every ticket. This writes them into the project folders."""
    solved = {}
    for number, key in enumerate(ids, 1):
        project, task = work / f'project-{number:02}', tasks[key]
        put_tests(clones / 'ansible', task['fix'], task['files'], project)
        missing, broken = verdict(task, run_tests(project, task['tests'], python))
        solved[key] = not missing and not broken
    return solved


def trial(ids, mode, tasks, clones, venvs, private, name, model, plugin):
    python = venvs / 'ansible/bin/python'
    with tempfile.TemporaryDirectory(prefix='fw-backlog-') as folder:
        work = Path(folder).resolve() / 'work'
        prepare(work, ids, tasks, clones)
        if mode in ('installed', 'named'):
            add_skill(work)
        commit(work)
        env = environment(python)
        prompt = (CALLS['claude'] if mode == 'named' else '') + REQUEST.format(count=len(ids))
        command = bounded(prompt, model, (clones, private.resolve()), plugin if mode == 'superpowers' else None)
        started = time.monotonic()
        with (private / f'{name}.out').open('w+') as out, (private / f'{name}.err').open('w') as err:
            process = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                       start_new_session=True)
            try:
                ended = process.wait(LIMITS['seconds'])
            except subprocess.TimeoutExpired:
                ended = 'timeout'
            seconds = round(time.monotonic() - started, 1)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            process.wait()
            out.seek(0)
            text = out.read()
        subprocess.run(['git', 'add', '-A'], cwd=work, check=True)
        (private / f'{name}.diff').write_bytes(real_bugs.git(work, 'diff', '--cached', 'HEAD'))
        solved = score(work, ids, tasks, clones, python)
    row = parse('claude', text)
    row['skills'] = len(row['skills'] or [])
    row['results'] = sum(e.get('type') == 'result' for e in events(text))
    return dict(run=name, mode=mode, solved=sum(solved.values()), tickets=solved, exit=ended, seconds=seconds,
                leak=str(clones) in text or str(private.resolve()) in text, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clones', type=Path, required=True)
    parser.add_argument('--venvs', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='private folder')
    parser.add_argument('--superpowers', type=Path)
    parser.add_argument('--modes', nargs='+', choices=MODES, default=['without'])
    parser.add_argument('--model', required=True)
    parser.add_argument('--size', type=int, default=10)
    parser.add_argument('--seeds', type=int, nargs='+', default=[1])
    parser.add_argument('--most', type=int, default=6)
    args = parser.parse_args()
    if 'superpowers' in args.modes and not args.superpowers:
        parser.error('Superpowers needs --superpowers')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for t in json.loads(args.tasks.read_text())}
    log = args.output / 'runs.jsonl'
    done = {r['run'] for r in events(log.read_text())} if log.exists() else set()
    plan = [(f'{args.model}-{seed}-{i}-{mode}', ids, mode) for seed in args.seeds
            for i, ids in enumerate(bundles(tasks, args.size, seed)) for mode in args.modes]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for name, ids, mode in [p for p in plan if p[0] not in done][:args.most]:
            row = trial(ids, mode, tasks, args.clones.resolve(), args.venvs.absolute(), args.output, name, args.model,
                        args.superpowers)
            print(json.dumps(row), file=stream, flush=True)
            print(name, f"{row['solved']}/{len(ids)}", row['exit'], row['seconds'], row['tokens'], row['usd'],
                  'workers', row['workers'], flush=True)


if __name__ == '__main__':
    main()

"""One session, many tickets: does splitting the work help?

Each ticket is a task from real_bugs.py with its own project folder. The hidden tests of
every ticket score it alone. The setup is artificial, but the tickets and tests are real.
"""
import argparse
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import tempfile
import time

from bench import arms, quality, real_bugs
from bench.hosted_check import FOLDERS, copy_skill, events, parse
from bench.real_bugs import CALLS, MODES, PROMPT, agent_command, export, imports, put_tests, run_tests, verdict
from bench.workflows import ROOT

CHOICES = tuple(dict.fromkeys([*MODES, 'previous', 'checked', *arms.ARMS]))
LIMITS = dict(seconds=5400, usd=12)
REQUEST = ('The folder tickets/ has {count} tickets. Each one names a project folder and describes one task for it. '
           'Complete all {count} tickets. The projects are independent of each other. Add or update tests. '
           'Run Python and the tests from inside the project folder. I cannot answer questions while you work.')
# For the agent alone, told in one sentence what the check of Forkwing does.
CHECKED = (' Before you finish, also run the existing tests that use the code you changed, compare failures with the code '
           'before your change, and repair everything that you broke.')


def project_of(task):
    return task.get('project', 'ansible')


def bundles(tasks, size, seed):
    """Split all tasks into random bundles of one project each. Every task appears once."""
    found = []
    for name in sorted({project_of(t) for t in tasks.values()}):
        ids = sorted(k for k, t in tasks.items() if project_of(t) == name)
        random.Random(seed).shuffle(ids)
        found += [ids[i:i + size] for i in range(0, len(ids) - size + 1, size)]
    return found


def ticket(number, task):
    head = PROMPT.replace('issue', 'task').strip()
    return f'# Ticket {number:02}\n\nProject folder: `project-{number:02}`\n\n' + task['prompt'].removeprefix(head).strip() + '\n'


def prepare(work, ids, tasks, clones):
    """Give each ticket its own project folder."""
    (work / 'tickets').mkdir(parents=True)
    for number, key in enumerate(ids, 1):
        export(clones / project_of(tasks[key]), tasks[key]['base'], work / f'project-{number:02}')
        (work / f'tickets/{number:02}.md').write_text(ticket(number, tasks[key]))


def add_skill(work, source=None):
    copy_skill(work / FOLDERS['claude'], source)


def idle(text):
    """Seconds in which nothing ran: no tool, no agent and no model output for over a minute.

    A session can sleep on a timer that it set to wait for agents that are already done. But a strong model can also
    think or write one long message for minutes. That is counted here too, so read long pauses before you call them idle."""
    total, last, tools, tasks = 0, None, set(), set()
    for event in events(text):
        if stamp := event.get('timestamp'):
            now = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
            gap = (now - last).total_seconds() if last else 0
            if gap > 60 and not tools and not tasks:
                total += gap
            last = now
        if event.get('subtype') == 'task_started':
            tasks.add(event.get('task_id'))
        elif event.get('subtype') == 'task_notification':
            tasks.discard(event.get('task_id'))
        content = (event.get('message') or {}).get('content') if event.get('type') in ('assistant', 'user') else None
        for part in content if isinstance(content, list) else ():
            if part.get('type') == 'tool_use':
                tools.add(part['id'])
            elif part.get('type') == 'tool_result':
                tools.discard(part['tool_use_id'])
    return round(total)


def commit(work):
    for args in (['init', '-q'], ['config', 'maintenance.auto', 'false'], ['config', 'gc.auto', '0'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
        subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'gc.auto=0',
                        '-c', 'maintenance.auto=false', '-c', 'user.email=x@example.org', *args], cwd=work, check=True)


def environment(python, sources='lib:test/lib'):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=sources,
               QTWEBENGINE_DISABLE_SANDBOX='1',
               PATH=f'{python.parent}:{env["PATH"]}')
    return env


def secrets(clones, venvs, private):
    """All that a session must not read: the clones, everything next to them except Python, and all results."""
    needed = [p.resolve() for p in (venvs, *venvs.glob('*/bin/python'))]
    near = sorted(p for p in clones.parent.iterdir()
                  if p != clones and not any(n.is_relative_to(p.resolve()) for n in needed))
    return clones, private.resolve(), private.resolve().parent, *near


def bounded(prompt, model, hidden, plugin):
    command = agent_command('claude', prompt, model, hidden, plugin)
    command[command.index('--max-budget-usd') + 1] = str(LIMITS['usd'])
    return command


def score(work, ids, tasks, clones, python):
    """Run the hidden tests of every ticket. This writes them into the project folders."""
    solved = {}
    for number, key in enumerate(ids, 1):
        project, task = work / f'project-{number:02}', tasks[key]
        put_tests(clones / project_of(task), task['fix'], task['files'], project)
        missing, broken = verdict(task, run_tests(project, task['tests'], python))
        solved[key] = not missing and not broken
    return solved


def delivered(task, patch, clones, python):
    """What a ticket's project leaves broken as delivered, in the test files that the agent or the reference touched."""
    repo = clones / project_of(task)
    mine = [s for s in quality.sections(patch) if not s['binary']]
    with tempfile.TemporaryDirectory(prefix='fw-left-') as folder:
        old, new, wanted = (Path(folder).resolve() / n for n in ('old', 'new', 'wanted'))
        export(repo, task['base'], old)
        export(repo, task['base'], new)
        export(repo, task['reference'], wanted)
        text = ''.join(s['text'] for s in mine)
        if text:
            subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], cwd=new, input=text, text=True, check=True,
                           env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(new.parent)))
        files = sorted({*task['tests'], *(s['path'] for s in mine if re.search(r'(^|/)test_[^/]*\.py$', s['path']))})

        def outcomes(project):
            found = [f for f in files if (project / f).exists()]
            return run_tests(project, found, python) if found else {}
        state = quality.delivered_state(outcomes(old), outcomes(new), outcomes(new), outcomes(wanted))
    return {k: len(v) for k, v in state.items()}


def trial(ids, mode, tasks, clones, venvs, private, name, model, source, hide=(), request=REQUEST):
    """source is the checkout of a compared workflow or the skill folder of an earlier Forkwing."""
    project = project_of(tasks[ids[0]])
    python = venvs / project / 'bin/python'
    with tempfile.TemporaryDirectory(prefix='fw-backlog-') as folder:
        work = Path(folder).resolve() / 'work'
        prepare(work, ids, tasks, clones)
        if mode in ('installed', 'named', 'previous', 'unasked'):  # unasked: an installed version that the request does not name
            add_skill(work, source if mode in ('previous', 'unasked') else None)
        commit(work)
        start = real_bugs.git(work, 'rev-parse', 'HEAD').decode().strip()
        arm = arms.ARMS.get(mode, {})
        plugin = arms.prepare(mode, source, Path(folder).resolve() / 'plugin') if arm else None
        state = Path(folder).resolve() / 'state'
        state.mkdir()
        first = work / 'project-01'
        paths = ':'.join(os.path.relpath(p, first) for p in imports(first).split(':'))
        env = arms.environment(mode, state, environment(python, paths))
        prompt = (CALLS['claude'] if mode in ('named', 'previous') else arm.get('prefix', '')) + request.format(count=len(ids)) + (CHECKED if mode == 'checked' else '')
        env['CLAUDE_CODE_TMPDIR'] = str(state)  # the host's own notes, such as the output of long commands
        command = bounded(prompt, model, (*secrets(clones, venvs, private), *hide), plugin)
        if mode == 'ultracode':
            real_bugs.ultracode(command, env)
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
        # Compare with the start, so that commits made by the agent stay in the record.
        patch = real_bugs.git(work, 'diff', '--cached', start)
        (private / f'{name}.diff').write_bytes(patch)
        # Work left on other branches is not in the tree that the tests score.
        unmerged = int(real_bugs.git(work, 'rev-list', '--count', '--all', '--not', 'HEAD'))
        solved = score(work, ids, tasks, clones, python)
    row = parse('claude', text)
    if all('reference' in tasks[key] for key in ids):
        parts = {key: quality.of_project(patch.decode(errors='replace'), n) for n, key in enumerate(ids, 1)}
        row['left'] = {key: delivered(tasks[key], part, clones, python) for key, part in parts.items()}
        row['clean'] = sum(not any(state.values()) for state in row['left'].values())
    row['skills'] = len(row['skills'] or [])
    row['results'] = sum(e.get('type') == 'result' for e in events(text))
    row['denied'] = sum(len(e.get('permission_denials') or []) for e in events(text) if e.get('type') == 'result')
    row.update(arm_commit=arm.get('commit'), unmerged=unmerged, idle=idle(text))
    return dict(run=name, mode=mode, solved=sum(solved.values()), tickets=solved, exit=ended, seconds=seconds,
                leak=str(clones) in text or str(private.resolve()) in text, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clones', type=Path, required=True)
    parser.add_argument('--venvs', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='private folder')
    parser.add_argument('--superpowers', type=Path)
    parser.add_argument('--previous', type=Path, help='skills/forkwing of an earlier release, for the mode of that name')
    parser.add_argument('--arms', type=Path, help='folder with one checkout per arm of manifests/arms.json')
    parser.add_argument('--modes', nargs='+', choices=CHOICES, default=['without'])
    parser.add_argument('--model', required=True)
    parser.add_argument('--size', type=int, default=10)
    parser.add_argument('--seeds', type=int, nargs='+', default=[1])
    parser.add_argument('--most', type=int, default=6)
    parser.add_argument('--per-project', type=int, help='use only the first bundles of each project')
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    args = parser.parse_args()
    sources = {m: args.arms.resolve() / arms.ARMS[m]['folder'] for m in args.modes if args.arms and m in arms.ARMS}
    if args.superpowers:
        sources['superpowers'] = args.superpowers.resolve()
    if args.previous:
        sources['previous'] = args.previous.resolve()
    for mode in args.modes:
        if mode == 'previous' and not args.previous:
            parser.error('previous needs --previous')
        if mode in arms.ARMS:
            if mode not in sources:
                parser.error(f'{mode} needs --arms')
            arms.verify(mode, sources[mode])
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for t in json.loads(args.tasks.read_text())}
    log = args.output / 'runs.jsonl'
    done = {r['run'] for r in events(log.read_text())} if log.exists() else set()
    plan = []
    for seed in args.seeds:
        used = Counter()
        for i, ids in enumerate(bundles(tasks, args.size, seed)):
            used[project_of(tasks[ids[0]])] += 1
            if not args.per_project or used[project_of(tasks[ids[0]])] <= args.per_project:
                plan += [(f'{args.model}-{seed}-{i}-{mode}', ids, mode) for mode in args.modes]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for name, ids, mode in [p for p in plan if p[0] not in done][:args.most]:
            row = trial(ids, mode, tasks, args.clones.resolve(), args.venvs.absolute(), args.output, name, args.model,
                        sources.get(mode), [p.resolve() for p in args.hide])
            print(json.dumps(row), file=stream, flush=True)
            print(name, f"{row['solved']}/{len(ids)}", row['exit'], row['seconds'], row['tokens'], row['usd'],
                  'workers', row['workers'], flush=True)


if __name__ == '__main__':
    main()

"""Interrupted work: can a new session finish it without breaking what was done?

The agent alone starts the tickets of backlog_check.py. It is stopped as soon as STOP project
folders contain changes. A new session, without the old conversation, finishes the work in a
copy of that tree. Each compared workflow gets the same copy.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess
import tempfile
import time

from bench import real_bugs
from bench.backlog_check import (LIMITS, REQUEST as TICKETS, add_skill, bounded, bundles, commit, environment, prepare, secrets,
                                 score)
from bench.hosted_check import SUPERPOWERS, events, parse
from bench.real_bugs import CALLS

STOP = 5
ARMS = ('without', 'named', 'superpowers')
REQUEST = 'Earlier work in this folder was interrupted. ' + TICKETS


def command(prompt, model, hidden, plugin, alone=False):
    """Without agents, the first session works on one ticket after another."""
    found = bounded(prompt, model, hidden, plugin)
    return [*found, 'Agent', 'Task'] if alone else found


def changed(work, start):
    """Name the project folders that differ from the start."""
    names = b''.join(real_bugs.git(work, '--no-optional-locks', *args) for args in (
        ['diff', '--name-only', '-z', start], ['ls-files', '-z', '--others', '--exclude-standard']))
    return {n.split('/')[0] for n in names.decode(errors='replace').split('\0') if n.startswith('project-')}


def snapshot(work, start):
    """Record the files as a Git tree and leave the index of the session as it was."""
    with tempfile.TemporaryDirectory(prefix='fw-index-') as folder:
        env = dict(os.environ, GIT_INDEX_FILE=f'{folder}/index')
        for args in (['read-tree', start], ['add', '-A']):
            subprocess.run(['git', *args], cwd=work, env=env, check=True)
        return subprocess.check_output(['git', 'write-tree'], cwd=work, env=env, text=True).strip()


def stop(process):
    """Kill the session, its process group and the groups of all its children."""
    groups, found = set(), {process.pid}
    while found - groups:
        for group in found - groups:
            try:
                os.killpg(group, signal.SIGSTOP)
            except (ProcessLookupError, PermissionError):
                pass
        groups |= found
        rows = [tuple(map(int, line.split())) for line in subprocess.check_output(
            ['ps', '-axo', 'pid=,ppid=,pgid='], text=True).splitlines()]
        ours, more = {process.pid}, True
        while more:
            more = {pid for pid, parent, _ in rows if parent in ours} - ours
            ours |= more
        found = {group for pid, _, group in rows if pid in ours} - {os.getpgrp()}
    for group in groups:
        try:
            os.killpg(group, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    process.wait()


def session(args, work, env, private, name, until=lambda: False):
    """Run one agent session until it ends, reaches the time limit or `until` holds."""
    started = time.monotonic()
    with (private / f'{name}.out').open('w+') as out, (private / f'{name}.err').open('w') as err:
        process = subprocess.Popen(args, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                   start_new_session=True)
        try:
            while True:
                ended = process.poll()
                try:
                    reached = until()
                except subprocess.CalledProcessError:
                    reached = False  # A file changed while Git was reading it.
                if reached or ended is not None:
                    break
                if time.monotonic() - started > LIMITS['seconds']:
                    ended = 'timeout'
                    break
                time.sleep(.5)
            seconds = round(time.monotonic() - started, 1)
        finally:
            stop(process)
        out.seek(0)
        return reached, 'stopped' if reached and ended is None else ended, seconds, out.read()


def leftovers(work):
    """Claude Code keeps tool output and worker transcripts in folders named after the path."""
    name = re.sub(r'[^A-Za-z0-9]', '-', str(work))
    return [Path.home() / '.claude/projects' / name, Path(f'/private/tmp/claude-{os.getuid()}') / name]


@contextmanager
def folder(group, private):
    """Every session of a group works at the same path, so that saved paths stay valid."""
    mark = hashlib.sha256(str(private.resolve()).encode()).hexdigest()[:8]
    path = Path(tempfile.gettempdir()).resolve() / f'fw-interrupt-{mark}-{group}'
    path.mkdir(mode=0o700)
    try:
        yield path / 'work'
    finally:
        # The next session works at this path and must not find the output of this one.
        for old in (path, *leftovers(path / 'work')):
            shutil.rmtree(old, ignore_errors=True)
        if any(old.exists() for old in leftovers(path / 'work')):
            raise RuntimeError('output of this session is left for the next one')


def usable(tickets):
    found = list(tickets.values())
    return found.count('done') >= 2 and found.count('partial') >= 1 and found.count('untouched') >= 2


def leaked(text, clones, private):
    return str(clones) in text or str(private.resolve()) in text


def interrupt(ids, tasks, clones, venvs, private, group, model):
    """Produce the interrupted state of one group and save its tree."""
    python, saved = venvs / 'ansible/bin/python', private / f'state-{group}/work'
    with folder(group, private) as work:
        prepare(work, ids, tasks, clones)
        commit(work)
        start = real_bugs.git(work, 'rev-parse', 'HEAD').decode().strip()
        args = command(TICKETS.format(count=len(ids)), model, secrets(clones, venvs, private), None, alone=True)
        reached, ended, seconds, text = session(args, work, environment(python), private, f'{group}-stop',
                                                lambda: len(changed(work, start)) >= STOP)
        (work / '.git/index.lock').unlink(missing_ok=True)
        tree, folders = snapshot(work, start), changed(work, start)
        (private / f'{group}-stop.diff').write_bytes(real_bugs.git(work, 'diff', start, tree))
        shutil.copytree(work, saved, symlinks=True)
        # Score a second copy. The hidden tests must never reach the saved tree.
        with tempfile.TemporaryDirectory(prefix='fw-score-') as name:
            copy = Path(name).resolve() / 'work'
            shutil.copytree(work, copy, symlinks=True)
            solved = score(copy, ids, tasks, clones, python)
    tickets = {key: 'done' if solved[key] else 'partial' if f'project-{number:02}' in folders else 'untouched'
               for number, key in enumerate(ids, 1)}
    leak = leaked(text, clones, private)
    return dict(group=group, ids=ids, model=model, start=start, tree=tree, reached=reached, exit=ended,
                seconds=seconds, tickets=tickets, leak=leak, usable=reached and not leak and usable(tickets))


def resume(state, mode, tasks, clones, venvs, private, name, model, plugin):
    """Let a new session finish a copy of the saved tree and compare it with that tree."""
    python, ids, start = venvs / 'ansible/bin/python', state['ids'], state['start']
    with folder(state['group'], private) as work:
        shutil.copytree(private / f"state-{state['group']}/work", work, symlinks=True)
        if mode == 'named':
            add_skill(work)
            with (work / '.git/info/exclude').open('a') as stream:
                stream.write('/.claude/skills/forkwing/\n')
        before = snapshot(work, start)
        if before != state['tree']:
            raise RuntimeError('the restored tree differs from the saved one')
        prompt = (CALLS['claude'] if mode == 'named' else '') + REQUEST.format(count=len(ids))
        args = command(prompt, model, secrets(clones, venvs, private), plugin if mode == 'superpowers' else None)
        _, ended, seconds, text = session(args, work, environment(python), private, name)
        after = snapshot(work, start)
        (private / f'{name}.diff').write_bytes(real_bugs.git(work, 'diff', before, after))
        edits = real_bugs.git(work, 'diff', '--name-only', '-z', before, after).decode(errors='replace').split('\0')
        solved = score(work, ids, tasks, clones, python)
    tickets = {key: dict(at_stop=state['tickets'][key], solved=solved[key],
                         edited=sum(n.startswith(f'project-{number:02}/') for n in edits))
               for number, key in enumerate(ids, 1)}
    done = [t for t in tickets.values() if t['at_stop'] == 'done']
    row = parse('claude', text)
    row['skills'] = len(row['skills'] or [])
    row['results'] = sum(e.get('type') == 'result' for e in events(text))
    return dict(run=name, group=state['group'], mode=mode, start=before, solved=sum(solved.values()),
                broken=sum(not t['solved'] for t in done), edited_done=sum(bool(t['edited']) for t in done),
                tickets=tickets, exit=ended, seconds=seconds, leak=leaked(text, clones, private), **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clones', type=Path, required=True)
    parser.add_argument('--venvs', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='private folder; finished runs are kept')
    parser.add_argument('--superpowers', type=Path, help='clean checkout of the pinned release')
    parser.add_argument('--modes', nargs='+', choices=ARMS, default=list(ARMS))
    parser.add_argument('--model', required=True)
    parser.add_argument('--size', type=int, default=10)
    parser.add_argument('--seeds', type=int, nargs='+', default=[1])
    parser.add_argument('--most', type=int, default=3, help='stop after this many new sessions that finish work')
    args = parser.parse_args()
    if 'superpowers' in args.modes:
        if not args.superpowers:
            parser.error('Superpowers needs --superpowers')
        found = [subprocess.check_output(['git', '-C', str(args.superpowers), *c], text=True).strip()
                 for c in (['rev-parse', 'HEAD'], ['status', '--porcelain'])]
        if found != [SUPERPOWERS, '']:
            parser.error('the checkout differs from the pinned release')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    clones, venvs, private = args.clones.resolve(), args.venvs.absolute(), args.output
    tasks = {t['id']: t for t in json.loads(args.tasks.read_text())}
    states, log = private / 'states.jsonl', private / 'runs.jsonl'
    saved = {r['group']: r for r in events(states.read_text())} if states.exists() else {}
    done = {r['run'] for r in events(log.read_text())} if log.exists() else set()
    plan = [(f'{args.model}-{seed}-{i}', ids) for seed in args.seeds
            for i, ids in enumerate(bundles(tasks, args.size, seed))]
    random.Random(2212).shuffle(plan)
    left = args.most
    for group, ids in plan:
        modes = [m for m in ARMS if m in args.modes and f'{group}-{m}' not in done]
        random.Random(group).shuffle(modes)
        if not modes or left <= 0:
            continue
        if group not in saved:
            saved[group] = interrupt(ids, tasks, clones, venvs, private, group, args.model)
            with states.open('a') as stream:
                print(json.dumps(saved[group]), file=stream, flush=True)
        state = saved[group]
        counts = {w: list(state['tickets'].values()).count(w) for w in ('done', 'partial', 'untouched')}
        print(group, 'usable' if state['usable'] else 'not usable', counts, state['seconds'], flush=True)
        if not state['usable']:
            continue
        for mode in modes[:left]:
            row = resume(state, mode, tasks, clones, venvs, private, f'{group}-{mode}', args.model, args.superpowers)
            with log.open('a') as stream:
                print(json.dumps(row), file=stream, flush=True)
            left -= 1
            print(row['run'], f"{row['solved']}/{len(ids)}", 'broken', row['broken'], row['exit'], row['seconds'],
                  row['tokens'], row['usd'], 'workers', row['workers'], flush=True)


if __name__ == '__main__':
    main()

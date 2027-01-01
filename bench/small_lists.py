"""Small lists: does Forkwing do them without extra agents? Rules: docs/tests/small-lists.md.

python3.11 -m bench.small_lists verify --cases CASES
python3.11 -m bench.small_lists run --cases CASES --old REPOSITORY --new REPOSITORY --folder PRIVATE [--host claude|codex] [--output ROWS.jsonl]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time

from bench.activation_sandbox import run_host
from bench.agent_host import environment, guard
from bench.codex_read import agents
from bench.hosted_check import CALLS, command, events
from bench.same_file import SKIP, git, passes, session, start

CODEX_MODEL = 'gpt-6.3-astra'
WAYS = {'alone': 'Claude Code alone', 'old': 'Forkwing 1.12.1', 'new': 'Forkwing with the new instructions'}
REQUEST = ('The folder tickets/ has {count} tickets for this project. Complete all {count} tickets. Add or update tests in tests/. '
           'Run them with `{tests}`. I cannot answer questions while you work.')


def node(case):
    return any((case / 'hidden').glob('*.mjs'))


def hidden(project, case):
    found = {}
    for test in sorted((case / 'hidden').iterdir()):
        if test.suffix == '.py':
            found[test.stem] = passes(project, [test.stem], {test.name: test})
        elif test.suffix == '.mjs':
            with tempfile.TemporaryDirectory(prefix='fw-same-') as name:
                top = Path(name).resolve()
                shutil.copytree(project, top / 'project', ignore=SKIP)
                shutil.copy(test, top / 'project' / test.name)
                run = subprocess.run([*guard(top, offline=True), str(top / 'bin/node'), test.name], cwd=top / 'project',
                                     env=environment(top), capture_output=True, text=True, timeout=120)
                found[test.name.removesuffix('.test.mjs')] = run.returncode == 0
    return found


def verify(case):
    before, after = hidden(case / 'base', case), hidden(case / 'reference', case)
    count = len(list((case / 'tickets').glob('*.md')))
    old = [k for k in before if 'old' in k]
    good = all(after.values()) and len(old) == 1 and len(before) == count + 1 and all(before[k] == (k in old) for k in before)
    return case.name, count, 'ok' if good else (before, after)


def known_sum(values):
    values = list(values)
    return None if None in values else sum(values)


def codex_session(project, prompt, private, name, hide, model):
    # A home of its own, because Codex always reads the personal AGENTS.md. The login is a link that we never open.
    env = environment(project.parent)
    env['PATH'] = f"{project.parent}/bin:{os.environ['PATH']}"
    login = Path(env['HOME']) / '.codex/auth.json'
    login.parent.mkdir()
    env['CODEX_HOME'] = str(login.parent)
    login.symlink_to(Path.home() / '.codex/auth.json')
    cmd = command('codex', prompt, {}, model)
    cmd[-1:-1] = ['--web-search', 'disabled', '--effort', 'medium']
    started = time.monotonic()
    try:
        run = run_host(None, project, env, cmd, 1800, capture=True)
    except subprocess.TimeoutExpired as problem:
        raise RuntimeError(f'{name}: timeout') from problem
    finally:
        if not login.is_symlink():  # Codex renewed it here, so the old one may stop working. Keep it and stop everything.
            shutil.move(login, private / 'renewed-login.json')
            (private / 'STOP').touch()
    seconds = round(time.monotonic() - started, 1)
    (private / f'{name}.out').write_bytes(run.stdout)
    (private / f'{name}.err').write_bytes(run.stderr)
    text = run.stdout.decode(errors='replace')
    rows = list(events(text))
    turns = [e.get('usage') or {} for e in rows if e.get('type') == 'turn.completed']
    if run.returncode or not turns:
        raise RuntimeError(f'{name}: exit {run.returncode}, no successful session')
    usage = {k: known_sum(t.get(k) for t in turns)
             for k in ('input_tokens', 'cached_input_tokens', 'output_tokens')}
    # Cached input is part of input. The ephemeral stream can omit child usage.
    tokens = known_sum((usage['input_tokens'], usage['output_tokens']))
    _, children = agents(text)
    items = (e.get('item') or {} for e in rows if e.get('type') == 'item.completed')
    missing = any(i.get('tool') == 'spawn_agent' and i.get('status') == 'completed' and not i.get('receiver_thread_ids') for i in items)
    # workspace-write allows outside reads. Flag even a mention of a protected path.
    leak = any(str(p) in text for p in hide) or bool(re.search(r'case-[\w-]+/(hidden|reference)\b', text))
    return dict(host='codex', model=model, exit=run.returncode, seconds=seconds, leak=leak,
                workers=None if missing else len(children), tokens=tokens, **usage)


def trial(case, way, rep, private, repositories, hide, host='claude', model=CODEX_MODEL):
    name = f'{case.name}-{way}-{rep}'
    with tempfile.TemporaryDirectory(prefix='fw-same-') as folder:
        project = Path(folder).resolve() / 'project'
        start(project, case)
        shutil.copytree(case / 'tickets', project / 'tickets')
        if way != 'alone':
            agent = ['--agent', 'claude-code'] if host == 'claude' else []
            subprocess.run(['node', str(repositories[way] / 'bin/forkwing.mjs'), *agent], cwd=project, check=True, capture_output=True)
        git(project, 'add', '-A', '-f')
        git(project, 'commit', '-q', '-m', 'Tickets')
        count = len(list((case / 'tickets').glob('*.md')))
        tests = 'node --test' if node(case) else 'python3 -m unittest discover -s tests'
        prompt = CALLS[host] * (way != 'alone') + REQUEST.format(count=count, tests=tests)
        run = (session(project, prompt, private, name, hide, way) if host == 'claude' else
               codex_session(project, prompt, private, name, hide, model))
        result = hidden(project, case)
        keep = private / 'projects' / name
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(project, keep, ignore=SKIP)
    return dict(run=name, case=case.name, way=way, rep=rep, tickets=count, hidden=result, right=all(result.values()), **run)


def report(rows, host='claude'):
    total = {}
    codex = host == 'codex'
    if codex:
        print('Codex reports input plus output tokens. Worker usage may be missing. Agents are direct starts by the lead.')
        print('| Way | Right | Tokens | Seconds | Leaks | Agents started |\n|---|---:|---:|---:|---:|---:|')
    else:
        print('| Way | Right | Price | Agents started |\n|---|---:|---:|---:|')
    for way, title in WAYS.items():
        mine = [r for r in rows if r['way'] == way]
        if codex:
            title = 'Codex alone' if way == 'alone' else title
            price = known_sum(r['tokens'] for r in mine)
            cost = f"{price if price is not None else 'unknown'} | {sum(r['seconds'] for r in mine):.1f} | {sum(r['leak'] for r in mine)}"
        else:
            price = sum(r['usd'] or 0 for r in mine)
            cost = f"${price:.2f}"
        total[way] = sum(r['right'] for r in mine), price
        workers = known_sum(r['workers'] for r in mine)
        print(f"| {title} | {total[way][0]} of {len(mine)} | {cost} | {workers if workers is not None else 'unknown'} |")
    right, price = total['new']

    def within(way, ratio):
        other = total[way][1]
        return None if price is None or other is None else price <= ratio * other

    print(dict(right=all(right >= total[w][0] - 1 for w in ('alone', 'old')), near_alone=within('alone', 1.25),
               cheaper_than_old=within('old', .75)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('verify', 'run'))
    parser.add_argument('--host', choices=('claude', 'codex'), default='claude')
    parser.add_argument('--rounds', type=int, default=2)
    parser.add_argument('--ways', nargs='+', choices=tuple(WAYS), default=list(WAYS))
    parser.add_argument('--model', default=CODEX_MODEL, help='Codex model (default: %(default)s)')
    for name in ('cases', 'old', 'new', 'folder', 'output'):
        parser.add_argument(f'--{name}', type=Path)
    parser.add_argument('--hide', type=Path, nargs='*', default=[])
    args = parser.parse_args()
    cases = sorted(p.resolve() for p in args.cases.glob('case-*'))
    if args.action == 'verify':
        with ThreadPoolExecutor(4) as pool:
            found = list(pool.map(verify, cases))
        print(*found, sep='\n')
        raise SystemExit(len(found) != 8 or any(f[2] != 'ok' for f in found))
    private = args.folder.resolve()
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    log, lock, limit = private / 'runs.jsonl', threading.Lock(), []
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    if any(r.get('host', 'claude') != args.host or (args.host == 'codex' and r['model'] != args.model) for r in rows):
        parser.error('use a separate --folder for each host and model')
    done = {r['run'] for r in rows}
    repositories = dict(old=args.old.resolve(), new=args.new.resolve())
    hide = [args.cases.resolve(), private, *(p.resolve() for p in args.hide)]

    def one(step):
        case, way, rep = step
        if limit or f'{case.name}-{way}-{rep}' in done or (private / 'STOP').exists():
            return
        if args.host == 'claude':
            from bench import quota
            quota.wait(private.parent)
        try:
            row = trial(case, way, rep, private, repositories, hide, args.host, args.model)
        except RuntimeError as problem:
            print('REPEAT', problem, flush=True)
            limit.append(1)
            return
        with lock:
            rows.append(row)
            with log.open('a') as stream:
                print(json.dumps(row), file=stream)
        cost = f"${row['usd'] or 0:.2f}" if args.host == 'claude' else f"{row['tokens']} tokens" + (' LEAK' if row['leak'] else '')
        print(row['run'], 'right' if row['right'] else [k for k, v in row['hidden'].items() if not v], cost,
              f"{row['seconds']:.0f} s", 'agents', row['workers'], flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, [(c, w, r) for r in range(1, args.rounds + 1) for c in cases for w in args.ways]))
    if len(rows) == len(cases) * len(WAYS) * args.rounds:
        report(rows, args.host)
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in sorted(rows, key=lambda r: r['run'])))


if __name__ == '__main__':
    main()

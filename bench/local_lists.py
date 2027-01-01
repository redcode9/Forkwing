"""Lists of small tickets for one local model: the agent alone against Forkwing with one session per ticket.

python3.11 -m bench.local_lists --scripts FORKWING/skills/forkwing/scripts --cases CASES --out ROWS.jsonl [--only case-1 ...]
Rules: docs/tests/step-by-step.md. Run it again with the same arguments to resume.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from bench import agent_host, one_machine
from bench.activation_sandbox import run_host
from bench.cloud import hosts, machine

if not one_machine.MAC:  # A disposable root Colab. This changes the guards that the next imports take.
    TOOLS = Path('/content/tools')
    os.environ['PATH'] = f"{TOOLS}:{os.environ['PATH']}"
    hosts.configure(TOOLS, False)

from bench.same_file import git, start  # noqa: E402
from bench.small_lists import REQUEST, hidden, node  # noqa: E402

WAYS = ('alone', 'relay', 'steps', 'installed')  # installed: the request of alone with the skill in the project
SECONDS = dict(small=420, ornith=900)  # for each ticket of a list, the same for every way


def trial(case, way, port, scripts, seed, seconds, keep=None, host='pi'):
    count = len(list((case / 'tickets').glob('*.md')))
    tests = 'node --test' if node(case) else 'python3 -m unittest discover -s tests'
    prompt = REQUEST.format(count=count, tests=tests)
    usage, errors = [], []
    with tempfile.TemporaryDirectory(prefix='fw-local-') as name, machine.proxy(port, 0, host, seed, usage, errors,
                                                                                        listen=1234 if way == 'installed' else 0) as (url, calls):
        machine.request(port, '/slots/0?action=erase', {})
        top = Path(name).resolve()
        work = top / 'project'
        env = agent_host.environment(top)
        (top / 'home/.pi/agent').mkdir(parents=True)
        if one_machine.MAC:  # /usr/bin/git is a launcher that needs seconds for each call in the sandbox.
            (top / 'bin/git').symlink_to(subprocess.check_output(['/usr/bin/xcrun', '--find', 'git'], text=True).strip())
        start(work, case)
        shutil.copytree(case / 'tickets', work / 'tickets')
        if way == 'installed':
            subprocess.run(['node', str(scripts.parents[2] / 'bin/forkwing.mjs'), '--agent', host], cwd=work, check=True, capture_output=True)
        git(work, 'add', '-A', '-f')
        git(work, 'commit', '-q', '-m', 'Tickets')
        cmd = agent_host.command(host, 'local', prompt, top, env, f'http://127.0.0.1:{url}/v1')
        exe = cmd[:cmd.index('--print' if host == 'pi' else 'run')]
        if way != 'alone' and host == 'pi':  # OpenCode is already there
            program = top / 'bin' / host
            program.write_text('#!/bin/sh\nexec ' + ' '.join(exe) + ' "$@"\n')
            program.chmod(0o755)
        if way in ('relay', 'steps'):
            shutil.copytree(scripts, top / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
            cmd = ['python3', str(top / 'scripts/local.py'), 'run', host, '--upstream', f'http://127.0.0.1:{url}', '--model', 'local',
                   '--project', str(work)]
            cmd += (['--tasks', str(work / 'tickets'), '--test', tests, '--minutes', str(seconds / 120), '--'] if way == 'steps' else
                    ['--', '--print' if host == 'pi' else 'run', prompt])
        if one_machine.MAC:
            modules = next(p for p in Path(exe[1]).parents if p.name == 'node_modules') if host == 'pi' else Path(exe[0]).parent
            outer = agent_host.guard(top, port=url, binary=modules, server=True)
        else:
            hosts.SESSION.uid = hosts.FIRST + seed % 900
            env.update(USER='runner', LOGNAME='runner', LANG='C.UTF-8')
            outer = hosts.prefix(top)
        began = time.monotonic()
        try:
            run = run_host(None, work, env, outer + cmd, count * seconds, capture=True)
            code, text = run.returncode, run.stdout + run.stderr
        except subprocess.TimeoutExpired as problem:
            code, text = 'timeout', problem.stdout or b''
        took = time.monotonic() - began
        if not one_machine.MAC:
            hosts.leftovers()
        if keep:
            shutil.copytree(work, keep / f'{case.name}-{way}-{seed}', dirs_exist_ok=True)
            (keep / f'{case.name}-{way}-{seed}.txt').write_bytes(text)
        result = hidden(work, case)
        own = subprocess.run([*agent_host.guard(top, offline=True), *tests.split()], cwd=work, env=env, capture_output=True).returncode == 0
        known = all(usage) and bool(usage)
        return dict(exit=code, seconds=round(took), tickets=count, hidden=result, solved=sum(v for k, v in result.items() if 'old' not in k),
                    old=all(v for k, v in result.items() if 'old' in k), own_tests=own, turns=len(usage), errors=errors,
                    read=sum(u['read'] for u in usage) if known else None, written=sum(u['written'] for u in usage) if known else None,
                    end=text.decode(errors='replace')[-1500:].replace(str(top), 'TOP'))


def report(rows):
    print('| Way | Tickets solved | Lists with old behaviour broken | Lists whose own tests fail | Minutes |\n|---|---:|---:|---:|---:|')
    for way in WAYS:
        mine = [r for r in rows if r['way'] == way]
        if mine:
            print(f"| {way} | {sum(r['solved'] for r in mine)} of {sum(r['tickets'] for r in mine)} | {sum(not r['old'] for r in mine)} of {len(mine)} | "
                  f"{sum(not r['own_tests'] for r in mine)} | {sum(r['seconds'] for r in mine) / 60:.0f} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('scripts', 'cases', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--ways', nargs='+', choices=WAYS, default=['alone', 'steps'])
    parser.add_argument('--use', choices=tuple(SECONDS), default='small')
    parser.add_argument('--round', type=int, default=1)
    parser.add_argument('--host', choices=('pi', 'opencode'), default='pi')
    parser.add_argument('--keep', type=Path, help='folder for the projects and the words of the agent')
    parser.add_argument('--window', type=int, default=32768, help='context that Pi may use, the server has 32768')
    parser.add_argument('--server', type=Path, default=one_machine.LOCAL / 'bin/engine/llama-b13747/llama-server')
    parser.add_argument('--model', type=Path, default=one_machine.LOCAL / 'models' / one_machine.MODEL)
    args = parser.parse_args()
    agent_host.WINDOW = args.window
    agent_host.OPENCODE_LIMIT = dict(limit=dict(context=args.window, output=4096))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in args.out.read_text().splitlines()] if args.out.exists() else []
    done = {(r['case'], r['way'], r['round']) for r in rows}
    cases = [c for c in sorted(args.cases.resolve().glob('case-*')) if not args.only or c.name in args.only]
    with one_machine.server(args) as engines:
        for number, case in enumerate(cases):
            for way in args.ways if number % 2 else args.ways[::-1]:
                if (case.name, way, args.round) in done:
                    continue
                if engines[0][1].poll() is not None or one_machine.MAC and one_machine.level() < 2:
                    sys.exit('the model stopped or less than 2% of memory is free')
                row = dict(case=case.name, host=args.host, way=way, round=args.round, model=args.use, window=args.window,
                           **trial(case, way, engines[0][0], args.scripts.resolve(), 20270101 + 100 * args.round + number, SECONDS[args.use], args.keep, args.host))
                rows.append(row)
                with args.out.open('a') as stream:
                    print(json.dumps(row), file=stream)
                print(case.name, way, f"{row['solved']} of {row['tickets']}", 'old ok' if row['old'] else 'OLD BROKEN',
                      'own tests ok' if row['own_tests'] else 'own tests fail', row['exit'], row['seconds'], 's', row['turns'], 'turns', flush=True)
    report(rows)


if __name__ == '__main__':
    main()

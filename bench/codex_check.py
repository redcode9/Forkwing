"""Does Forkwing work in Codex with a real model? Rules: docs/tests/codex-check.md.

python3.11 -m bench.codex_check --clones CLONES --venvs VENVS --tasks TASKS... --folder PRIVATE --most 1
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from bench import real_bugs
from bench.backlog_check import REQUEST, commit, environment, prepare, score
from bench.hosted_check import CALLS, FOLDERS, copy_skill, events
from bench.real_bugs import imports
from bench.trap_tickets import same_tasks
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/codex-check.json').read_text())
SECONDS = 2400


def unrounded_dollars(usage, price=PLAN['usd_per_million']):
    """List price of the API. A ChatGPT plan pays with its allowance instead."""
    cached = usage.get('cached_input_tokens', 0)
    return ((usage['input_tokens'] - cached) * price['input'] + cached * price['cached']
            + usage['output_tokens'] * price['output']) / 1e6


def dollars(usage, price=PLAN['usd_per_million']):
    return round(unrounded_dollars(usage, price), 4)


def usages(folder):
    """The last total of each thread, because the event stream may leave out the agents."""
    found = []
    for path in sorted(folder.rglob('rollout-*.jsonl')):
        totals = [e['payload']['info']['total_token_usage'] for e in events(path.read_text(errors='replace'))
                  if (e.get('payload') or {}).get('type') == 'token_count' and (e['payload'].get('info') or {}).get('total_token_usage')]
        found += totals[-1:]
    return found


def session(step, tasks, args):
    name, ids, python = step['run'], step['tickets'], args.venvs.absolute() / 'ansible/bin/python'
    with tempfile.TemporaryDirectory(prefix='fw-codex-', ignore_cleanup_errors=True) as folder:
        top = Path(folder).resolve()
        work, home = top / 'work', top / 'codex'
        prepare(work, ids, tasks, args.clones.resolve())
        copy_skill(work / FOLDERS['codex'])
        commit(work)
        start = real_bugs.git(work, 'rev-parse', 'HEAD').decode().strip()
        # A home of its own, because Codex always reads the personal AGENTS.md. The login is a link that we never open.
        home.mkdir(mode=0o700)
        login = home / 'auth.json'
        login.symlink_to(Path.home() / '.codex/auth.json')
        first = work / 'project-01'
        env = environment(python, ':'.join(os.path.relpath(p, first) for p in imports(first).split(':')))
        env = {k: v for k, v in env.items() if not k.startswith(('GITHUB', 'GH_'))}
        env.update(CODEX_HOME=str(home), HOME=str(top))
        command = ['codex', 'exec', '--json', '-s', 'workspace-write', '-m', PLAN['model'],
                   '-c', f'model_reasoning_effort="{PLAN["effort"]}"', CALLS['codex'] + REQUEST.format(count=len(ids))]
        started = time.monotonic()
        with (args.folder / f'{name}.out').open('w') as out, (args.folder / f'{name}.err').open('w') as err:
            process = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
            try:
                ended = process.wait(SECONDS)
            except subprocess.TimeoutExpired:
                ended = 'timeout'
            seconds = round(time.monotonic() - started, 1)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            process.wait()
        linked = login.is_symlink()
        if not linked:  # Codex renewed the login here. Without this the old one could stop working.
            shutil.move(login, args.folder / 'renewed-login.json')
        if (home / 'sessions').is_dir():
            shutil.copytree(home / 'sessions', args.folder / f'{name}.sessions')
        subprocess.run(['git', 'add', '-A'], cwd=work, check=True)
        (args.folder / f'{name}.diff').write_bytes(real_bugs.git(work, 'diff', '--cached', start))
        solved = score(work, ids, tasks, args.clones.resolve(), python)
    found = usages(args.folder / f'{name}.sessions')
    return dict(run=name, tickets=solved, solved=sum(solved.values()), exit=ended, seconds=seconds, threads=len(found),
                usd=round(sum(map(dollars, found)), 2), linked=linked)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('clones', 'venvs', 'folder'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, nargs='+', required=True)
    parser.add_argument('--most', type=int, default=1, help='sessions in this call')
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.folder = args.folder.resolve()
    tasks = {t['id']: t for path in args.tasks for t in json.loads(path.read_text())}
    same_tasks(tasks, PLAN)
    log = args.folder / 'runs.jsonl'
    done = list(events(log.read_text())) if log.exists() else []
    for step in [s for s in PLAN['order'] if s['run'] not in {r['run'] for r in done}][:args.most]:
        spent = [r['usd'] for r in done]
        if done and (sum(spent) + max(spent) > PLAN['stop_usd'] or not all(spent) or not done[-1]['linked']):
            raise SystemExit(f'stopped after ${sum(spent):.2f}: the next session may cost too much, or a cost or the login is unclear')
        done.append(session(step, tasks, args))
        with log.open('a') as stream:
            print(json.dumps(done[-1]), file=stream)
        print({k: v for k, v in done[-1].items() if k not in ('tickets', 'solved')}, flush=True)


if __name__ == '__main__':
    main()

"""One fixed comparison. See docs/tests/every-agent.md for the rules."""
import argparse
from collections import defaultdict
from decimal import Decimal
import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from bench import agent_host as host
from bench.activation_sandbox import run_host
from bench.every_task import SUITE, TASKS, grade, verify
from bench.hosted_check import ROOT, sources
from bench.runner import digest
from bench.workflows import tree_digest

PAGE = ROOT / 'docs/tests/every-agent.md'
PIN = 'a512ad73f427bd5a0af3083187d349c40970a0a6e997636ac690eafd7d211f7a'
PAIRS = [('claude', 'claude-opus-5-6', False), ('codex', 'gpt-6.3-astra', False),
         ('claude', 'claude-haiku-5-5', False), ('claude', 'claude-sonnet-5-6', False),
         ('claude', 'claude-opus-5-5', False), ('opencode', 'local', True), ('pi', 'local', True)]
SECONDS = 600
WAYS = ('plain', 'installed', 'named')
START, END = '<!-- results -->', '<!-- end results -->'


def plan(named):
    for task in TASKS:
        for rep in range(1, 4):
            for way in sorted(WAYS if named else WAYS[:2], key=lambda w: digest([2212, task, rep, w])):
                yield task, rep, way


def total(rows, field, partial=False):
    values = [r[field] for r in rows]
    known = [Decimal(str(n)) for n in values if type(n) in (int, float) and math.isfinite(n) and n >= 0]
    if known and (partial or len(known) == len(values)):
        return sum(known)


def wins(rows, task):
    return sum(r['solved'] for r in rows if r['task'] == task)


def decision(plain, other, *, cloud=False):
    expected = sorted((t, i) for t in TASKS for i in range(1, 4))
    for side in (plain, other):
        if sorted((r['task'], r['rep']) for r in side) != expected:
            return 'incomplete'
    if any(wins(plain, t) >= 2 and wins(other, t) < wins(plain, t) for t in TASKS):
        return 'worse'
    incomplete = any(r['errors'] or r['exit'] != 0 for side in (plain, other) for r in side)
    for field in ('tokens',) if cloud else ('tokens', 'seconds'):
        baseline, observed = total(plain, field), total(other, field)
        if not baseline or not observed:
            incomplete = True
            if observed is None:
                observed = total(other, field, partial=True)
        if baseline and observed and 10 * observed > 11 * baseline:
            return 'worse'
    if incomplete:
        return 'unknown'
    gain = sum(wins(other, t) - wins(plain, t) for t in TASKS)
    if cloud:
        return 'better' if gain > 0 else 'never worse'
    cheaper = any(total(plain, k) and total(other, k) is not None and
                  round(4 * total(other, k) - 3 * total(plain, k), 9) <= 0 for k in ('usd', 'seconds'))
    return 'better' if gain > 0 or gain == 0 and cheaper else 'never worse'


def table(records, *, cloud=False):
    groups = {} if cloud else {pair: defaultdict(list) for pair in PAIRS}
    for r in records:
        pair = r['host'], r['model'], r['local']
        groups.setdefault(pair, defaultdict(list))[r['way']].append(r)
    metrics = ('tokens',) if cloud else ('tokens', 'usd', 'seconds')
    columns = 'Tokens' if cloud else 'Tokens | USD | Seconds'
    yield f'| Host | Model | Way | Solves by task | Broken | {columns} | Loaded | Check | Result |'
    yield '|---' * (8 + len(metrics)) + '|'
    for (name, model, local), ways in groups.items():
        for way in WAYS if 'named' in ways else WAYS[:2]:
            cells = [name, model + (' (local)' if local else ''), way]
            rows = ways[way]
            if not rows:
                cells.extend(['not measured'] * (5 + len(metrics)))
            else:
                cells.append(' / '.join(str(wins(rows, t)) if any(r['task'] == t for r in rows)
                                        else 'not measured' for t in TASKS))
                cells.append(str(sum(bool(r['broken']) for r in rows)) if all(r['broken'] is not None for r in rows) else 'unknown')
                for k in metrics:
                    value = total(rows, k)
                    cells.append('unknown' if value is None else str(round(float(value), 4)) if k != 'tokens' else str(value))
                for k in ('loaded', 'checked'):
                    cells.append(str(sum(r[k] for r in rows)) if all(r[k] is not None for r in rows) else 'unknown')
                cells.append(f'{len(rows)}/15' if way == 'plain' else decision(ways['plain'], rows, cloud=cloud))
            yield '| ' + ' | '.join(cells) + ' |'


def read(path):
    if not path.exists():
        return []
    rows, seen = [], set()
    for line in path.read_text().splitlines():
        row = json.loads(line)
        key = tuple(row[k] for k in ('host', 'model', 'local', 'task', 'rep', 'way'))
        if (key in seen or row['suite'] != PIN or row.get('synthetic') is not False
                or key[3:] not in plan(row['named']) or type(row['solved']) is not bool):
            raise ValueError('duplicate or foreign record')
        seen.add(key)
        rows.append(row)
    return rows


def report():
    rows = read(host.STORE / 'runs.jsonl')
    text = PAGE.read_text()
    before, rest = text.split(START)
    _, after = rest.split(END)
    lines = list(table(rows))
    for r in rows:
        failures = [*(r['failed'] or []), *(r['broken'] or []), *r['errors']]
        if r['usd'] is None:
            failures.append('price unknown')
        if failures or not r['solved']:
            label = '{host} {model} {way} {task} #{rep} (exit {exit})'.format(**r)
            lines.append('\n- ' + label + (' ' + ', '.join(failures) if failures else ''))
    PAGE.write_text(before + START + '\n\n' + '\n'.join(lines) + '\n\n' + END + after)


def trial(row, url, log):
    name, task, way, model = (row[k] for k in ('host', 'task', 'way', 'model'))
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp).resolve()
        env, link, prompt = host.setup(top, name, way, SUITE[task])
        work = top / 'project'
        cmd = host.command(name, model, prompt, top, env, url)
        login = None if url else host.credentials(name, link)
        prefix = host.isolation(name, cmd, top, env, urlsplit(url).port if url else None, login)
        row.update(solved=False, failed=None, broken=None, loaded=None, checked=None, seconds=None,
                   tokens=None, usd=None, exit='interrupted', errors=['interrupted'], prompt=digest(prompt))
        # Reserve the slot before dispatch. A killed process leaves an explicit loss.
        save(log, row)
        started = time.monotonic()
        try:
            try:
                result = run_host(None, work, env, prefix + cmd, SECONDS, capture=True)
                row['exit'], output = result.returncode, result.stdout
            except subprocess.TimeoutExpired as e:
                row['exit'], output = 'timeout', e.stdout or b''
            row['seconds'] = round(time.monotonic() - started, 3)
            row['errors'] = []
            try:
                row.update(host.receipt(name, model, output.decode(errors='replace'), top, bool(url)))
            except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
                row['errors'].append('receipt ' + type(exc).__name__)
            if work.is_symlink() or not work.is_dir():
                raise RuntimeError('missing checkout')
            files = sources(work, ('.cjs', '.js', '.mjs'))
            row.update(grade(task, files))
            row['solved'] = (row['exit'] == 0 and not row['failed'] and not row['broken']
                             and not set(row['errors']) - {'missing tokens', 'missing worker usage'})
        except Exception as exc:
            row['solved'] = False
            if row['exit'] == 'interrupted':
                row.update(exit='launch failed', errors=[], seconds=round(time.monotonic() - started, 3))
            row['errors'].append(type(exc).__name__)
        if login and (not link.is_symlink() or link.readlink() != login):
            row['errors'].append('login replaced')
        save(log, row, finish=True)


def save(path, row, finish=False):
    if finish:
        lines = path.read_text().splitlines()
        pending = json.loads(lines.pop())
        if pending['exit'] != 'interrupted' or any(pending[k] != row[k] for k in ('host', 'model', 'task', 'rep', 'way')):
            raise RuntimeError('missing reserved slot')
        with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as out:
            for line in lines:
                print(line, file=out)
            print(json.dumps(row), file=out, flush=True)
            os.fsync(out.fileno())
        os.replace(out.name, path)
        return
    with path.open('a') as stream:
        print(json.dumps(row), file=stream, flush=True)
        os.fsync(stream.fileno())


def run(args):
    folder = host.STORE
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise SystemExit('Use a private results folder')
    with (folder / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        key = dict(host=args.host, model=args.model, local=bool(args.url))
        path = folder / 'runs.jsonl'
        rows = [r for r in read(path) if all(r[k] == v for k, v in key.items())]
        pin = dict(**key, suite=PIN, synthetic=False, named=args.named, endpoint=digest(args.url),
                   skill=tree_digest(ROOT / 'skills/forkwing'),
                   protocol=digest([p.read_text() for p in (Path(__file__), Path(host.__file__),
                                                            ROOT / 'bench/every_task.py', ROOT / 'bin/forkwing.mjs',
                                                            ROOT / 'bench/hosted_check.py', ROOT / 'bench/codex_check.py',
                                                            ROOT / 'bench/manifests/codex-check.json')]))
        if any(any(r[k] != v for k, v in pin.items()) for r in rows):
            raise SystemExit('Changed protocol, skill, endpoint or ways. Keep the original comparison.')
        schedule = list(plan(args.named))
        if [(r['task'], r['rep'], r['way']) for r in rows] != schedule[:len(rows)]:
            raise SystemExit('Unexpected run order')
        if len(rows) == len(schedule):
            report()
            return
        verify()
        host.dry_run(args.host, native=args.host == 'claude')
        for task, rep, way in schedule[len(rows):]:
            row = dict(pin, task=task, rep=rep, way=way)
            trial(row, args.url, path)
            print(task, rep, way, row['solved'], row['exit'], row['errors'], flush=True)
            if set(row['errors']) & {'sandbox', 'login replaced'} or row['exit'] == 'launch failed':
                report()
                raise SystemExit('Host, isolation or login failure. Stopped.')
        report()


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ('verify', 'dry-run', 'report', 'run'):
        action.add_argument('--' + option, action='store_true')
    parser.add_argument('--host', choices=host.FOLDERS)
    parser.add_argument('--model')
    parser.add_argument('--url', help='http://127.0.0.1:PORT/v1')
    parser.add_argument('--named', action='store_true')
    args = parser.parse_args(argv)
    if digest(SUITE) != PIN:
        parser.error('the tasks changed')
    if args.report:
        report()
    elif args.verify:
        verify()
    elif args.dry_run:
        for name in [args.host] if args.host else host.FOLDERS:
            host.dry_run(name, native=name == 'claude')
    else:
        if not args.host or not args.model or re.search(r'[|\x00-\x1f<>]', args.model):
            parser.error('supply --host and --model')
        if args.host not in host.LOGIN and not args.url:
            parser.error('OpenCode and Pi require --url for a local model. Project commands share host access.')
        if args.url is not None and not host.loopback(args.url):
            parser.error('use http://127.0.0.1:PORT/v1')
        run(args)

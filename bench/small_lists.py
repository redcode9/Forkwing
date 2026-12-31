"""Small lists: does Forkwing do them without extra agents? Rules: docs/tests/small-lists.md.

python3.11 -m bench.small_lists verify --cases CASES
python3.11 -m bench.small_lists run --cases CASES --old REPOSITORY --new REPOSITORY --folder PRIVATE [--output ROWS.jsonl]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

from bench import quota
from bench.agent_host import environment, guard
from bench.same_file import SKIP, git, passes, session, start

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


def trial(case, way, rep, private, repositories, hide):
    name = f'{case.name}-{way}-{rep}'
    with tempfile.TemporaryDirectory(prefix='fw-same-') as folder:
        project = Path(folder).resolve() / 'project'
        start(project, case)
        shutil.copytree(case / 'tickets', project / 'tickets')
        if way != 'alone':
            subprocess.run(['node', str(repositories[way] / 'bin/forkwing.mjs'), '--agent', 'claude-code'], cwd=project, check=True, capture_output=True)
        git(project, 'add', '-A', '-f')
        git(project, 'commit', '-q', '-m', 'Tickets')
        count = len(list((case / 'tickets').glob('*.md')))
        tests = 'node --test' if node(case) else 'python3 -m unittest discover -s tests'
        run = session(project, '/forkwing ' * (way != 'alone') + REQUEST.format(count=count, tests=tests), private, name, hide, way)
        result = hidden(project, case)
        keep = private / 'projects' / name
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(project, keep, ignore=SKIP)
    return dict(run=name, case=case.name, way=way, rep=rep, tickets=count, hidden=result, right=all(result.values()), **run)


def report(rows):
    total = {}
    print('| Way | Right | Price | Agents started |\n|---|---:|---:|---:|')
    for way, title in WAYS.items():
        mine = [r for r in rows if r['way'] == way]
        total[way] = (sum(r['right'] for r in mine), sum(r['usd'] or 0 for r in mine))
        print(f"| {title} | {total[way][0]} of {len(mine)} | ${total[way][1]:.2f} | {sum(r['workers'] for r in mine)} |")
    right, price = total['new']
    print(dict(right=all(right >= total[w][0] - 1 for w in ('alone', 'old')), near_alone=price <= 1.25 * total['alone'][1],
               cheaper_than_old=price <= .75 * total['old'][1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('verify', 'run'))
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
    done = {r['run'] for r in rows}
    repositories = dict(old=args.old.resolve(), new=args.new.resolve())
    hide = [args.cases.resolve(), private, *(p.resolve() for p in args.hide)]

    def one(step):
        case, way, rep = step
        if limit or f'{case.name}-{way}-{rep}' in done:
            return
        quota.wait(private.parent)
        try:
            row = trial(case, way, rep, private, repositories, hide)
        except RuntimeError as problem:
            print('REPEAT', problem, flush=True)
            limit.append(1)
            return
        with lock:
            rows.append(row)
            with log.open('a') as stream:
                print(json.dumps(row), file=stream)
        print(row['run'], 'right' if row['right'] else [k for k, v in row['hidden'].items() if not v], f"${row['usd'] or 0:.2f}",
              f"{row['seconds']:.0f} s", 'agents', row['workers'], flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, [(c, w, r) for r in (1, 2) for c in cases for w in WAYS]))
    if len(rows) == len(cases) * len(WAYS) * 2:
        report(rows)
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in sorted(rows, key=lambda r: r['run'])))


if __name__ == '__main__':
    main()

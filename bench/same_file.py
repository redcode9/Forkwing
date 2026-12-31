"""Two tickets change one file, git merges them, does it still work? Rules: docs/tests/same-file.md.

python3.11 -m bench.same_file verify --cases CASES
python3.11 -m bench.same_file check --cases CASES --skill SKILL
python3.11 -m bench.same_file run --cases CASES --installer FORKWING.mjs --folder PRIVATE [--output ROWS.jsonl]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from bench.agent_host import environment, guard
from bench.hosted_check import events, parse
from bench.real_bugs import agent_command, ultracode
from bench.small_agents import by_model

MODEL, LIMITS, STOP = 'claude-sonnet-5-6', dict(seconds=1800, usd=3), 60
WAYS = {'split': 'Split and merge', 'alone': 'Claude Code alone', 'forkwing': 'Forkwing', 'ultracode': 'Ultracode'}
REQUEST = ('The folder tickets/ has {count} for this project. Complete {all}. Add or update tests in tests/. '
           'Run them with `python3 -m unittest discover -s tests`. I cannot answer questions while you work.')
SKIP = shutil.ignore_patterns('__pycache__', '.git', '.claude', 'tickets', '.forkwing', '.look')


def python_first(env):
    """The cases need the Python that runs this program, under the name python3."""
    folder = Path(tempfile.gettempdir()).resolve() / 'fw-same-python'
    folder.mkdir(exist_ok=True)
    if not (folder / 'python3').exists():
        (folder / 'python3').symlink_to(sys.executable)
    return dict(env, PATH=f"{folder}:{env['PATH']}")


def git(folder, *args, check=True):
    return subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'gc.auto=0',
                           '-c', 'maintenance.auto=false', '-c', 'commit.gpgsign=false', *args], cwd=folder, check=check, capture_output=True, text=True)


def start(folder, case):
    shutil.copytree(case / 'base', folder, ignore=SKIP)
    git(folder, 'init', '-q', '-b', 'start')
    git(folder, 'add', '-A', '-f')
    git(folder, 'commit', '-q', '-m', 'Start')


def branch(repo, name, source):
    """One branch per ticket. source is a folder with the whole project, or with its changed files only."""
    git(repo, 'checkout', '-q', '-b', name, 'start')
    if (source / 'README.md').exists():  # a whole project can also delete files
        for path in git(repo, 'ls-files').stdout.split('\n'):
            if path and not (source / path).exists():
                (repo / path).unlink()
    shutil.copytree(source, repo, ignore=SKIP, dirs_exist_ok=True)
    git(repo, 'add', '-A', '-f')
    git(repo, 'commit', '-q', '--allow-empty', '-m', name)


def merge(repo, names):
    """Merge in order. Returns the files that git could not merge by itself."""
    git(repo, 'checkout', '-q', '-b', 'merged', 'start')
    conflicts = []
    for name in names:
        if git(repo, 'merge', '-q', '--no-edit', name, check=False).returncode == 0:
            continue
        found = git(repo, 'diff', '--name-only', '--diff-filter=U').stdout.split()
        conflicts += found
        if any(not p.startswith('tests/') for p in found):
            return conflicts
        for path in found:  # keep the lines of both sides
            sides = []
            for stage in (2, 1, 3):
                shown = git(repo, 'show', f':{stage}:{path}', check=False)
                side = repo / '.git' / f'side-{stage}'
                side.write_text(shown.stdout if shown.returncode == 0 else '')
                sides.append(str(side))
            (repo / path).write_text(git(repo, 'merge-file', '-p', '--union', *sides, check=False).stdout)
        git(repo, 'add', '-A', '-f')
        git(repo, 'commit', '-q', '-m', name)
    return conflicts


def passes(project, tests, extra=None):
    """Run unittest offline in a copy of the project. extra: files to put in first."""
    with tempfile.TemporaryDirectory(prefix='fw-same-') as name:
        top = Path(name).resolve()
        shutil.copytree(project, top / 'project', ignore=SKIP)
        for path, source in (extra or {}).items():
            (top / 'project' / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, top / 'project' / path)
        run = subprocess.run([*guard(top, offline=True), sys.executable, '-sB', '-m', 'unittest', *tests], cwd=top / 'project',
                             env=environment(top), capture_output=True, text=True, timeout=120)
        ran = re.search(r'^Ran (\d+) test', run.stderr, re.M)
        return run.returncode == 0 and bool(ran) and int(ran[1]) > 0


OWN = ('discover', '-s', 'tests')


def grade(project, case):
    hidden = {p.stem: passes(project, [p.stem], {p.name: p}) for p in sorted((case / 'hidden').glob('test_*.py'))}
    kept = {p.relative_to(case / 'base').as_posix(): p for p in sorted((case / 'base/tests').rglob('*.py'))
            if (q := case / 'reference' / p.relative_to(case / 'base')).exists() and q.read_bytes() == p.read_bytes()}
    old = {p: passes(project, [p[:-3].replace('/', '.')], kept) for p in kept if Path(p).name.startswith('test')}
    fault = hidden['test_ticket1'] and hidden['test_ticket2'] and not hidden['test_together']
    return dict(hidden=hidden, old=old, fault=fault, right=all(hidden.values()) and all(old.values()), own_tests=passes(project, OWN))


def verify(case):
    """What rule 2 asks for, again with our own program."""
    faults = []

    def want(found, wanted, about):
        if found != wanted:
            faults.append(about)
    want(passes(case / 'base', OWN), True, 'the tests of the start fail')
    result = grade(case / 'reference', case)
    want(result['right'] and result['own_tests'], True, 'the reference is not right')
    with tempfile.TemporaryDirectory(prefix='fw-same-') as name:
        repo = Path(name).resolve() / 'project'
        start(repo, case)
        for n in '1234':
            hidden = case / f'hidden/test_ticket{n}.py'
            want(passes(case / 'base', [hidden.stem], {hidden.name: hidden}), False, f'ticket {n} passes at the start')
            branch(repo, f'ticket-{n}', case / 'alone' / n)
            want(passes(repo, [hidden.stem], {hidden.name: hidden}) and passes(repo, OWN), True, f'ticket {n} fails alone')
        want(merge(repo, [f'ticket-{n}' for n in '1234']), [], 'the merge has conflicts')
        both = case / 'hidden/test_together.py'
        want(passes(repo, [both.stem], {both.name: both}), False, 'the merge is not broken')
        own = passes(repo, OWN)
    one, two = ({p.relative_to(case / 'alone' / n).as_posix() for p in (case / 'alone' / n).rglob('*.py')} for n in '12')
    want(any(not p.startswith('tests/') for p in one & two), True, 'tickets 1 and 2 share no file')
    return faults, own


def final_check(case, skill):
    """Rule 6: the changes of tickets 1 and 2 as git merges them, and check.py with the test command of each."""
    with tempfile.TemporaryDirectory(prefix='fw-same-') as name:
        repo = Path(name).resolve() / 'project'
        start(repo, case)
        commands = []
        for n in '12':
            branch(repo, f'ticket-{n}', case / 'alone' / n)
            files = sorted(p.stem for p in (case / 'alone' / n / 'tests').glob('test_*.py'))
            commands.append('python3 -m unittest ' + ' '.join('tests.' + f for f in files))
        merge(repo, ['ticket-1', 'ticket-2'])
        git(repo, 'checkout', '-q', 'start')
        git(repo, 'checkout', '-q', 'merged', '--', '.')  # not committed yet, as in a session
        env = python_first(dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        run = subprocess.run([sys.executable, str(skill / 'scripts/check.py'), *commands], cwd=repo, env=env, capture_output=True, text=True, timeout=300)
    lines = [line for line in run.stdout.split('\n') if re.match(r'(NEW FAIL|OLD FAIL|UNKNOWN|NOT RUN|Result)', line)]
    return dict(case=case.name, exit=run.returncode, noticed=run.returncode == 1 and 'NEW FAIL' in run.stdout, lines=lines)


def session(project, prompt, private, name, hidden, way):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
    env = python_first(dict(env, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1'))
    command = agent_command('claude', prompt, MODEL, hidden)
    limits = dict(seconds=3600, usd=10) if way == 'ultracode' else LIMITS
    command[command.index('--max-budget-usd') + 1] = str(limits['usd'])
    if way == 'ultracode':
        ultracode(command, env)
    started = time.monotonic()
    with (private / f'{name}.out').open('w+') as out, (private / f'{name}.err').open('w') as err:
        process = subprocess.Popen(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
        try:
            ended = process.wait(limits['seconds'])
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
    if ended and ('hit your' in text[-5000:] or not any(e.get('type') == 'result' for e in events(text))):
        raise RuntimeError(f'{name}: exit {ended}, limit of the account or fault of the program')
    row = parse('claude', text)
    row['skills'] = len(row['skills'] or [])
    return dict(exit=ended, seconds=seconds, by_model=by_model(text), leak=any(str(p) in text for p in hidden), **row)


def trial(case, way, private, installer, hidden):
    name = f'{case.name}-{way}'
    with tempfile.TemporaryDirectory(prefix='fw-same-') as folder:
        top = Path(folder).resolve()
        groups = [[n] for n in '1234'] if way == 'split' else [list('1234')]
        places, prompts = [], []
        for group in groups:
            project = top / f'work-{group[0]}' / 'project'
            project.parent.mkdir()
            start(project, case)
            (project / 'tickets').mkdir()
            for n in group:
                shutil.copy(case / f'tickets/{n}.md', project / 'tickets')
            if way == 'forkwing':
                subprocess.run(['node', str(installer), '--agent', 'claude-code'], cwd=project, check=True, capture_output=True)
            git(project, 'add', '-A', '-f')
            git(project, 'commit', '-q', '-m', 'Tickets')
            places.append(project)
            prompts.append('/forkwing ' * (way == 'forkwing') + (REQUEST.format(count='1 ticket', all='it') if way == 'split' else
                                                                 REQUEST.format(count='4 tickets', all='all 4 tickets')))
        with ThreadPoolExecutor(4) as pool:
            runs = list(pool.map(lambda job: session(job[1], job[2], private, f'{name}-{job[0]}', hidden, way), zip(range(1, 5), places, prompts)))
        conflicts, project = [], places[0]
        if way == 'split':
            project = top / 'merged'
            start(project, case)
            for n, place in enumerate(places, 1):
                branch(project, f'ticket-{n}', place)
            conflicts = merge(project, [f'ticket-{n}' for n in range(1, 5)])
        stopped = any(not p.startswith('tests/') for p in conflicts)
        keep = private / 'projects' / name
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(project, keep, ignore=SKIP)
        result = dict(hidden={}, old={}, fault=False, right=False, own_tests=None) if stopped else grade(project, case)
    return dict(case=case.name, way=way, **result, conflicts=conflicts, stopped=stopped, seconds=max(r['seconds'] for r in runs),
                usd=round(sum(r['usd'] or 0 for r in runs), 4), workers=sum(r['workers'] for r in runs), sessions=runs)


def report(rows):
    print('| Way | Right | This fault | Conflict in the program | Own tests noticed | Price |\n|---|---:|---:|---:|---:|---:|')
    for way, title in WAYS.items():
        mine = [r for r in rows if r['way'] == way]
        broken = [r for r in mine if r['fault']]
        print(f"| {title} | {sum(r['right'] for r in mine)} of {len(mine)} | {sum(r['fault'] for r in mine)} "
              f"| {sum(r['stopped'] for r in mine)} | {sum(r['own_tests'] is False for r in broken)} of {len(broken)} | ${sum(r['usd'] for r in mine):.2f} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('verify', 'check', 'run'))
    for name in ('cases', 'skill', 'installer', 'folder', 'output'):
        parser.add_argument(f'--{name}', type=Path)
    parser.add_argument('--hide', type=Path, nargs='*', default=[])
    parser.add_argument('--only', nargs='*', help='names such as case-1-split')
    args = parser.parse_args()
    cases = sorted(p.resolve() for p in args.cases.glob('case-*'))
    if args.action == 'verify':
        with ThreadPoolExecutor(4) as pool:
            found = list(pool.map(verify, cases))
        for case, (faults, own) in zip(cases, found):
            print(case.name, faults or 'ok', '| tests of the merged project', 'pass' if own else 'fail')
        raise SystemExit(any(faults for faults, _ in found) or len(cases) != 8)
    if args.action == 'check':
        rows = [final_check(case, args.skill.resolve()) for case in cases]
        for row in rows:
            print(json.dumps(row))
        print('new failure', sum(r['noticed'] for r in rows), 'unknown', sum(r['exit'] != 0 and not r['noticed'] for r in rows), 'passed', sum(r['exit'] == 0 for r in rows))
        return
    private = args.folder.resolve()
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    log, lock = private / 'runs.jsonl', threading.Lock()
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    done = {(r['case'], r['way']) for r in rows}
    hidden = [args.cases.resolve(), private, *(p.resolve() for p in args.hide)]
    plan = [(case, way) for case in cases for way in WAYS if (case.name, way) not in done and (not args.only or f'{case.name}-{way}' in args.only)]

    def one(step):
        if sum(r['usd'] for r in rows) > STOP:
            return
        try:
            row = trial(*step, private, args.installer.resolve(), hidden)
        except RuntimeError as problem:
            print('REPEAT', problem, flush=True)
            return
        with lock:
            rows.append(row)
            with log.open('a') as stream:
                print(json.dumps(row), file=stream)
        print(row['case'], row['way'], 'right' if row['right'] else [k for k, v in {**row['hidden'], **row['old']}.items() if not v],
              'conflicts', row['conflicts'], f"${row['usd']:.2f}", f"{row['seconds']:.0f} s", 'agents', row['workers'], flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, plan))
    rows.sort(key=lambda r: (r['case'], list(WAYS).index(r['way'])))
    report(rows)
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()

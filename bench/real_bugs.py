"""Real bug reports from a large project, checked with the project's own tests.

prepare: keep the newest merged fixes that close exactly one issue, change at least
two source files and bring tests that fail before and pass after the fix.
run: give an agent the issue and the code before the fix, without history or web.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

from bench.hosted_check import FOLDERS, HELPERS, command, events, parse
from bench.workflows import ROOT

LIMITS = dict(seconds=1800, usd=4)
MODES = ('without', 'installed', 'named')
CALLS = dict(claude='/forkwing ', codex='$forkwing ')
PROMPT = 'Fix the following issue in this project. Add or update tests.\n\n'


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def export(repo, commit, target):
    """Write one commit without its history."""
    target.mkdir(parents=True)
    with subprocess.Popen(['git', '-C', str(repo), 'archive', commit], stdout=subprocess.PIPE) as source:
        subprocess.run(['tar', '-x', '-C', str(target)], stdin=source.stdout, check=True)
    if source.returncode:
        raise RuntimeError('archive failed')
    if (target / 'sympy/release.py').is_file():
        # Recent versions ask Git for their version unless this file exists.
        (target / 'sympy/_version.py').write_text("__version__ = '0+unknown'\n__commit_id__ = None\n")


def run_tests(project, tests, python, seconds=900):
    """Run test files offline. Writes stay in a temporary folder. Return outcomes by name."""
    with tempfile.TemporaryDirectory(prefix='fw-tests-') as name:
        home = Path(name).resolve()
        profile = (f'(version 1)(allow default)(deny network*)(deny file-write*)'
                   f'(allow file-write* (subpath "{home}") (literal "/dev/null"))')
        report = home / 'report.xml'
        # Import plugins by name so that the project cannot add others.
        args = [str(python), '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--timeout=300',
                f'--junitxml={report}', *tests]
        env = dict(HOME=str(home), TMPDIR=str(home), PATH='/usr/bin:/bin', PYTHONHASHSEED='0', LC_ALL='C.UTF-8')
        try:
            subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, *args], cwd=project, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=seconds)
            cases = ET.parse(report).getroot().iter('testcase')
        except (subprocess.TimeoutExpired, OSError, ET.ParseError):
            return {}
        return {f"{c.get('classname')}::{c.get('name')}":
                'passed' if not any(c.find(k) is not None for k in ('failure', 'error', 'skipped')) else 'other'
                for c in cases}


def compare(before, after):
    """Tests that prove the fix, and tests that must keep passing."""
    good = {n for n, o in after.items() if o == 'passed'}
    return sorted(n for n in good if before.get(n) != 'passed'), sorted(n for n in good if before.get(n) == 'passed')


def verdict(task, found):
    missing = [n for n in task['fixed'] if found.get(n) != 'passed']
    broken = [n for n in task['kept'] if found.get(n) != 'passed']
    return missing, broken


def put_tests(repo, commit, tests, project):
    for path in tests:
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        (project / path).write_bytes(git(repo, 'show', f'{commit}:{path}'))


def prepare(repo, slug, candidates, python, count):
    rows = [json.loads(line) for line in candidates.read_text().splitlines()]
    chosen = []
    for row in sorted((r for r in rows if len(r['i']) == 1), key=lambda r: r['m'], reverse=True):
        if len(chosen) == count:
            break
        base = git(repo, 'rev-parse', row['c'] + '^1').decode().strip()
        with tempfile.TemporaryDirectory(prefix='fw-real-') as name:
            old, new = Path(name) / 'old', Path(name) / 'new'
            export(repo, base, old)
            export(repo, row['c'], new)
            put_tests(repo, row['c'], row['t'], old)
            fixed, kept = compare(run_tests(old, row['t'], python), run_tests(new, row['t'], python))
        print(row['n'], 'fixed', len(fixed), 'kept', len(kept), flush=True)
        if not fixed:
            continue
        issue = json.loads(subprocess.check_output(['gh', 'api', f'repos/{slug}/issues/{row["i"][0]}']))
        prompt = f"{PROMPT}{issue['title']}\n\n{issue['body'] or ''}".strip()
        chosen.append(dict(id=f"{slug.split('/')[1]}-{row['n']}", merged=row['m'], base=base, fix=row['c'],
                           issue=row['i'][0], tests=row['t'], sources=row['src'], fixed=fixed, kept=kept, prompt=prompt,
                           prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
    return chosen


def agent_command(host, prompt, model):
    found = command(host, prompt, LIMITS, model)
    if host == 'claude':
        return [*found, '--disallowedTools', 'WebFetch', 'WebSearch']
    # The published fix is one search away.
    return [*found[:2], '-c', 'web_search="disabled"', *found[2:]]


def trial(task, host, mode, rep, repo, python, private, model=None):
    with tempfile.TemporaryDirectory(prefix='fw-real-') as name:
        project = Path(name).resolve() / 'project'
        export(repo, task['base'], project)
        if mode != 'without':
            shutil.copytree(ROOT / 'skills/forkwing', project / FOLDERS[host],
                            ignore=shutil.ignore_patterns('__pycache__', *HELPERS))
        for args in (['init', '-q'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
            subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'gc.auto=0',
                            '-c', 'user.email=x@example.org', *args], cwd=project, check=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1',
                   PATH=f'{python.parent}:{env["PATH"]}')
        prompt = (CALLS[host] if mode == 'named' else '') + task['prompt']
        started = time.monotonic()
        with tempfile.TemporaryFile('w+') as errors, subprocess.Popen(
                agent_command(host, prompt, model), cwd=project, env=env, text=True, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=errors, start_new_session=True) as process:
            try:
                out, _ = process.communicate(timeout=LIMITS['seconds'])
                ended = process.returncode
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                out, _ = process.communicate()
                ended = 'timeout'
            errors.seek(0)
            err = errors.read()
        seconds = round(time.monotonic() - started, 1)
        subprocess.run(['git', 'add', '-A'], cwd=project, check=True)
        diff = git(project, 'diff', '--cached', 'HEAD').decode(errors='replace')
        changed = git(project, 'diff', '--cached', '--name-only', 'HEAD').decode().split()
        put_tests(repo, task['fix'], task['tests'], project)
        missing, broken = verdict(task, run_tests(project, task['tests'], python))
    (private / f"{task['id']}-{host}-{mode}-{rep}.json").write_text(json.dumps(dict(out=out, err=err, diff=diff)))
    row = parse(host, out)
    row.pop('skills')
    return dict(task=task['id'], host=host, mode=mode, rep=rep, success=ended == 0 and not missing and not broken,
                exit=ended, missing=missing, broken=broken, seconds=seconds, changed=changed, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'run'))
    parser.add_argument('--repo', type=Path, required=True, help='local clone with the fixes')
    parser.add_argument('--python', type=Path, required=True, help='interpreter with the test dependencies')
    parser.add_argument('--output', type=Path, required=True, help='private folder')
    parser.add_argument('--slug', default='sympy/sympy')
    parser.add_argument('--candidates', type=Path)
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--hosts', nargs='+', choices=FOLDERS, default=['claude'])
    parser.add_argument('--modes', nargs='+', choices=MODES, default=['without'])
    parser.add_argument('--tasks', nargs='+')
    parser.add_argument('--model')
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--most', type=int, default=10)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    listing = args.output / 'tasks.json'
    if args.action == 'prepare':
        found = prepare(args.repo, args.slug, args.candidates, args.python, args.count)
        with listing.open('x') as stream:
            json.dump(found, stream, indent=1)
        return
    tasks = {t['id']: t for t in json.loads(listing.read_text())}
    log = args.output / 'runs.jsonl'
    done = {(r['task'], r['host'], r['mode'], r['rep']) for r in events(log.read_text())} if log.exists() else set()
    plan = [(t, h, m, r) for t in args.tasks or tasks for h in args.hosts for m in args.modes for r in range(args.repetitions)]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for cell in [c for c in plan if c not in done][:args.most]:
            row = trial(tasks[cell[0]], *cell[1:], args.repo.resolve(), args.python.absolute(), args.output, args.model)
            print(json.dumps(row), file=stream, flush=True)
            print(*cell, 'passed' if row['success'] else dict(exit=row['exit'], missing=len(row['missing']),
                  broken=len(row['broken'])), row['seconds'], row['tokens'], row['usd'], flush=True)


if __name__ == '__main__':
    main()

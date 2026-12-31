"""Real bug reports from public projects, checked with each project's own tests.

import: take tasks from SWE-bench Pro, which also state requirements and interfaces.
prepare: keep the newest merged fixes that close exactly one issue, change at least
two source files and bring tests that fail before and pass after the fix.
run: give an agent the issue and the code before the fix, without history or web.

Folders: CLONES/<project> is a git clone, VENVS/<project> has its dependencies but not
its code, which could contain the fix. VERSIONS/<project> holds generated version files.
"""
import argparse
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
import xml.etree.ElementTree as ET

from bench.hosted_check import FOLDERS, SETTINGS, command, converse, copy_skill, events, foreign, parse
from bench.workflows import ROOT

LIMITS = dict(seconds=1800, usd=4)
MODES = ('without', 'installed', 'named', 'superpowers')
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
    name = repo.name
    package = next((p for p in (target / 'src' / name, target / name) if p.is_dir()), None)
    for source in (repo.parent.parent / 'versions' / name).glob('*.py'):
        if package:
            shutil.copy(source, package)


def imports(project):
    if (project / 'lib/ansible').is_dir():
        return f"{project / 'lib'}:{project / 'test/lib'}"
    return str(project / 'src' if (project / 'src').is_dir() else project)


def run_tests(project, tests, python, seconds=900):
    """Run test files with local connections only. Writes stay in the copy and a temporary folder. Return outcomes by name."""
    with tempfile.TemporaryDirectory(prefix='fw-tests-') as name:
        home = Path(name).resolve()
        profile = (f'(version 1)(allow default)(deny network*)(allow network-bind)(allow network-inbound)(allow network-outbound (remote ip "localhost:*"))(deny file-write*)'
                   f'(allow file-write* (subpath "{home}") (subpath "{project.resolve()}") (literal "/dev/null"))')
        report = home / 'report.xml'
        # Import plugins by name so that the project cannot add others.
        args = [str(python), '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--timeout=300',
                f'--junitxml={report}', *tests]
        env = dict(HOME=str(home), TMPDIR=str(home), PATH='/usr/bin:/bin', PYTHONHASHSEED='0', LC_ALL='C.UTF-8',
                   PYTHONPATH=imports(project), QTWEBENGINE_DISABLE_SANDBOX='1')  # it cannot start inside ours
        try:
            subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, *args], cwd=project, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=seconds)
            cases = ET.parse(report).getroot().iter('testcase')
        except (subprocess.TimeoutExpired, OSError, ET.ParseError):
            return {}
        return {f"{c.get('classname')}::{c.get('name')}":
                'skipped' if c.find('skipped') is not None else
                'failed' if any(c.find(k) is not None for k in ('failure', 'error')) else 'passed'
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


def prepare(clones, venvs, candidates, count, per_project, smallest):
    rows = [json.loads(line) for line in candidates.read_text().splitlines()]
    chosen, taken = [], {}
    rows = [r for r in rows if len(r['i']) == 1 and r['add'] + r['del'] >= smallest]
    for row in sorted(rows, key=lambda r: r['m'], reverse=True):
        slug = row['repo']
        name = slug.split('/')[1]
        if not (clones / name).is_dir() or taken.get(name, 0) == per_project:
            continue
        if len(chosen) == count:
            break
        repo, python = clones / name, venvs / name / 'bin/python'
        base = git(repo, 'rev-parse', row['c'] + '^1').decode().strip()
        with tempfile.TemporaryDirectory(prefix='fw-real-') as folder:
            old, new = Path(folder) / 'old', Path(folder) / 'new'
            export(repo, base, old)
            export(repo, row['c'], new)
            put_tests(repo, row['c'], row['t'], old)
            fixed, kept = compare(run_tests(old, row['t'], python), run_tests(new, row['t'], python))
        print(name, row['n'], 'fixed', len(fixed), 'kept', len(kept), flush=True)
        if not fixed:
            continue
        taken[name] = taken.get(name, 0) + 1
        issue = json.loads(subprocess.check_output(['gh', 'api', f'repos/{slug}/issues/{row["i"][0]}']))
        prompt = f"{PROMPT}{issue['title']}\n\n{issue['body'] or ''}".strip()
        chosen.append(dict(id=f"{name}-{row['n']}", repo=slug, merged=row['m'], base=base, fix=row['c'],
                           issue=row['i'][0], tests=row['t'], sources=row['src'], fixed=fixed, kept=kept, prompt=prompt,
                           prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
    return chosen


def short(name, tests):
    """Turn a report name (module.Class::test) into the published form without its file (Class.test)."""
    module, test = name.split('::', 1)
    for path in tests:
        prefix = path.removesuffix('.py').replace('/', '.')
        if module == prefix or module.startswith(prefix + '.'):
            return '.'.join(p for p in (module[len(prefix) + 1:], test) if p)
    return name


def import_pro(rows, clones, venvs, project, count, seed):
    """Take a random sample of SWE-bench Pro. Its tasks state requirements and interfaces."""
    repo, chosen = clones / project, []
    rows = sorted((r for r in rows if r['repo'].endswith('/' + project)), key=lambda r: r['instance_id'])
    random.Random(seed).shuffle(rows)
    for number, row in enumerate(rows):
        if len(chosen) == count:
            break
        base, tests = row['base_commit'], re.findall(r'^\+\+\+ b/(.*test_[^/]*\.py)$', row['test_patch'], re.M)
        with tempfile.TemporaryDirectory(prefix='fw-real-') as folder:
            old, new = Path(folder) / 'old', Path(folder) / 'new'
            subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '-q', '--detach', str(new), base], check=True)
            try:
                for patch in (row['patch'], row['test_patch']):
                    subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], input=patch, text=True, cwd=new, check=True)
                subprocess.run(['git', 'add', '-A', '-f'], cwd=new, check=True)
                tree = git(new, 'write-tree').decode().strip()
            finally:
                subprocess.run(['git', '-C', str(repo), 'worktree', 'remove', '--force', str(new)], check=True)
            fix = git(repo, '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                      'commit-tree', tree, '-p', base, '-m', 'Fix').decode().strip()
            export(repo, base, old)
            export(repo, fix, new)
            files = [n for n in git(repo, 'diff', '--name-only', base, fix).decode().split()
                     if re.search(r'^\+\+\+ b/' + re.escape(n) + '$', row['test_patch'], re.M)]
            put_tests(repo, fix, files, old)
            python = venvs / project / 'bin/python'
            fixed, kept = compare(run_tests(old, tests, python), run_tests(new, tests, python)) if tests else ([], [])
        listed, stable = ({n.split('::', 1)[-1].replace('::', '.') for n in json.loads(row[k])}
                          for k in ('fail_to_pass', 'pass_to_pass'))
        # Score only the tests that the benchmark publishes for the task.
        fixed, kept = ([n for n in names if short(n, tests) in wanted] for names, wanted in ((fixed, listed), (kept, stable)))
        print(number, row['instance_id'][:70], 'listed', len(listed), 'fixed', len(fixed), 'kept', len(kept), flush=True)
        # Every listed test must be reproducible here, or the task would be easier than published.
        if not fixed or listed - {short(n, tests) for n in fixed}:
            continue
        prompt = '\n\n'.join((PROMPT.replace('issue', 'task').strip(), row['problem_statement'],
                              '## Requirements', row['requirements'], '## Interface', row['interface']))
        chosen.append(dict(id=f'{project}-{number}', repo=row['repo'], instance=row['instance_id'], base=base, fix=fix,
                           tests=tests, files=files, sources=re.findall(r'^\+\+\+ b/(.*)$', row['patch'], re.M),
                           fixed=fixed, kept=kept, prompt=prompt, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
    return chosen


def agent_command(host, prompt, model, hidden=(), plugin=None, approve=False):
    found = command(host, prompt, LIMITS, model, plugin, approve)
    if host == 'claude':
        # Shell commands cannot reach the web, read the folders that hold the fix or touch the files of other sessions.
        others = foreign()
        sandbox = SETTINGS['sandbox'] | dict(network=dict(allowedDomains=[], allowLocalBinding=True),
                                             filesystem=dict(denyRead=[*map(str, hidden), *others],
                                                             denyWrite=[*sorted({str(p.parent) for p in hidden}), *others]))
        rules = dict(deny=[f'Read(/{p}/**)' for p in hidden])
        found[found.index('--settings') + 1] = json.dumps(dict(sandbox=sandbox, permissions=rules))
        return [*found, '--disallowedTools', 'WebFetch', 'WebSearch']
    # The published fix is one search away.
    return [*found[:2], '-c', 'web_search="disabled"', *found[2:]]


def ultracode(command, env):
    """Turn on Ultracode, allow its workflows and wait until all of its agents are done."""
    place = command.index('--settings') + 1
    command[place] = json.dumps(dict(json.loads(command[place]), ultracode=True))
    command[command.index('--allowedTools') + 1] = 'Skill,Workflow'
    env['CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS'] = '0'


def trial(task, host, mode, rep, repo, python, private, model=None, plugin=None, approve=False):
    with tempfile.TemporaryDirectory(prefix='fw-real-') as name:
        project = Path(name).resolve() / 'project'
        export(repo, task['base'], project)
        if mode in ('installed', 'named'):
            copy_skill(project / FOLDERS[host])
        for args in (['init', '-q'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
            subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'gc.auto=0',
                            '-c', 'user.email=x@example.org', *args], cwd=project, check=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1',
                   PYTHONPATH=imports(project), PATH=f'{python.parent}:{env["PATH"]}')
        prompt = (CALLS[host] if mode == 'named' else '') + task['prompt']

        def state():
            return subprocess.check_output(['git', 'status', '--porcelain'], cwd=project)
        before, answers = state(), 0
        started = time.monotonic()
        with tempfile.TemporaryFile('w+') as errors, subprocess.Popen(
                agent_command(host, prompt, model, (repo.parent, private.resolve()),
                              plugin if mode == 'superpowers' else None, approve),
                cwd=project, env=env, text=True, stdin=subprocess.PIPE if approve else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=errors, start_new_session=True) as process:
            if approve:
                out, ended, answers = converse(process, prompt, lambda: state() == before, LIMITS['seconds'])
            else:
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
        put_tests(repo, task['fix'], task.get('files', task['tests']), project)
        missing, broken = verdict(task, run_tests(project, task['tests'], python))
    (private / f"{task['id']}-{host}-{mode}-{rep}.json").write_text(json.dumps(dict(out=out, err=err, diff=diff)))
    row = parse(host, out)
    row['leak'] = str(repo.parent) in out or str(private.resolve()) in out
    row['skills'] = len(row['skills'] or [])
    return dict(task=task['id'], host=host, mode=mode, rep=rep, success=ended == 0 and not missing and not broken,
                exit=ended, answers=answers, missing=missing, broken=broken, seconds=seconds, changed=changed, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'import', 'run'))
    parser.add_argument('--clones', type=Path, required=True)
    parser.add_argument('--venvs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='private folder')
    parser.add_argument('--candidates', type=Path)
    parser.add_argument('--project', help='import: one project of SWE-bench Pro')
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--per-project', type=int, default=10)
    parser.add_argument('--smallest', type=int, default=0, help='least changed lines')
    parser.add_argument('--hosts', nargs='+', choices=FOLDERS, default=['claude'])
    parser.add_argument('--modes', nargs='+', choices=MODES, default=['without'])
    parser.add_argument('--tasks', nargs='+')
    parser.add_argument('--model')
    parser.add_argument('--superpowers', type=Path, help='clean checkout of the pinned release')
    parser.add_argument('--approve', action='store_true', help='approve a plan while nothing has changed')
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--most', type=int, default=10)
    args = parser.parse_args()
    clones, venvs = args.clones.resolve(), args.venvs.absolute()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    listing = args.output / 'tasks.json'
    if args.action != 'run':
        found = (prepare(clones, venvs, args.candidates, args.count, args.per_project, args.smallest)
                 if args.action == 'prepare' else
                 import_pro(json.loads(args.candidates.read_text()), clones, venvs, args.project, args.count, 2212))
        with listing.open('x') as stream:
            json.dump(found, stream, indent=1)
        return
    tasks = {t['id']: t for t in json.loads(listing.read_text())}
    if 'superpowers' in args.modes and (args.hosts != ['claude'] or not args.superpowers):
        parser.error('Superpowers needs --hosts claude and --superpowers')
    log = args.output / 'runs.jsonl'
    done = {(r['task'], r['host'], r['mode'], r['rep']) for r in events(log.read_text())} if log.exists() else set()
    plan = [(t, h, m, r) for t in args.tasks or tasks for h in args.hosts for m in args.modes for r in range(args.repetitions)]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for cell in [c for c in plan if c not in done][:args.most]:
            name = cell[0].rsplit('-', 1)[0]
            row = trial(tasks[cell[0]], *cell[1:], clones / name, venvs / name / 'bin/python', args.output, args.model,
                        args.superpowers, args.approve)
            print(json.dumps(row), file=stream, flush=True)
            print(*cell, 'passed' if row['success'] else dict(exit=row['exit'], missing=len(row['missing']),
                  broken=len(row['broken'])), row['seconds'], row['tokens'], row['usd'], flush=True)


if __name__ == '__main__':
    main()

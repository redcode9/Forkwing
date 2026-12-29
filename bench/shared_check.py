"""One repository, several tickets: may agents share a checkout?

backlog_check gives every ticket its own copy of the project. Here the tickets are tasks
whose fixes are all missing from one later commit of one project, so that the work can
meet in the same files. See docs/tests/shared-check.md.

validate: check candidate bundles with tests, without a model, and write the manifest.
run: give one agent session all tickets of a bundle in one repository.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import tempfile
import time

from bench.hosted_check import FOLDERS, copy_skill, SUPERPOWERS, events, parse
from bench.real_bugs import CALLS, MODES, PROMPT, agent_command, export, git, imports, put_tests, run_tests, short
from bench.workflows import ROOT

LIMITS = dict(seconds=5400, usd=12)
REQUEST = ('The folder tickets/ has {count} tickets about this project. Complete all {count} tickets. '
           'Add or update tests. Run Python and the tests from the project folder. '
           'I cannot answer questions while you work.')
# Paths that are never counted as edits outside the tickets' areas.
EXPECTED = ('test/', 'changelogs/', 'tickets/', '.claude/', '.forkwing/')
CHANGELOGS = ('changelogs/', 'doc/changelog.asciidoc')
# Other projects keep tests in other places. In Ansible, a test/ folder below lib/ holds source.
TESTS = re.compile(r'(^|/)tests/|(^|/)test_[^/]*\.py$')
# The unit tests of each project, for the grade of the delivered project.
SUITES = dict(ansible=['test/units'], openlibrary=['openlibrary', 'scripts/tests'], qutebrowser=['tests/unit'])
RULE = ('A task stays when, with the hidden tests of the host commit, all its listed failing tests fail with every task '
        'open, pass at the host commit and pass with only its own fix restored.')


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def prompt(row):
    """The task text, as real_bugs builds it."""
    return '\n\n'.join((PROMPT.replace('issue', 'task').strip(), row['problem_statement'],
                        '## Requirements', row['requirements'], '## Interface', row['interface']))


def ticket(number, row):
    head = PROMPT.replace('issue', 'task').strip()
    return f'# Ticket {number:02}\n\n' + prompt(row).removeprefix(head).strip() + '\n'


def listed(row, key):
    """Published test names by file."""
    found = {}
    for name in json.loads(row[key]):
        path, test = name.split('::', 1)
        found.setdefault(path, set()).add(test.replace('::', '.'))
    return found


def changed_by(patch):
    return sorted(set(re.findall(r'^diff --git a/.* b/(.*)$', patch, re.M)))


def test_files(row):
    found = {p for p in changed_by(row['test_patch'])
             if re.search(r'(^|/)test_[^/]*\.py$', p) and not p.startswith('test/integration/')}
    return sorted(found | set(listed(row, 'fail_to_pass')))


def index(repo, tree, steps):
    """Change a tree in a private index. No checkout is touched."""
    with tempfile.TemporaryDirectory(prefix='fw-index-') as folder:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / 'index'))

        def call(*args, text=None):
            return subprocess.run(['git', '-C', str(repo), *args], env=env, input=text, text=True, capture_output=True)
        call('read-tree', tree).check_returncode()
        failed = steps(call)
        written = call('write-tree')
        written.check_returncode()
        return written.stdout.strip(), failed


def apply(call, row, *flags):
    """Apply a task's two patches, or nothing. A three-way merge gets past later changes nearby."""
    both = row['test_patch'].rstrip('\n') + '\n' + row['patch'].rstrip('\n') + '\n'
    saved = call('write-tree')
    saved.check_returncode()
    for way in ((), ('--3way',)):
        if (call('apply', '--cached', '--whitespace=nowarn', *flags, *way, '-', text=both).returncode == 0
                and call('write-tree').returncode == 0):
            return True
        call('read-tree', saved.stdout.strip()).check_returncode()
    return False


def start_tree(repo, host, rows):
    """The host commit with these tasks undone, newest first. Also return the tasks that do not undo."""
    order = git(repo, 'rev-list', '--topo-order', host).decode().split()
    newest = sorted(rows, key=lambda r: order.index(r['base_commit']))
    return index(repo, host, lambda call: [r['instance_id'] for r in newest if not apply(call, r, '-R')])


def with_tests(repo, tree, host, files):
    """The tree with the host's version of the hidden test files."""
    def steps(call):
        for line in git(repo, 'ls-tree', '-r', host, '--', *files).decode().splitlines():
            meta, path = line.split('\t', 1)
            mode, _, blob = meta.split()
            call('update-index', '--add', '--cacheinfo', f'{mode},{blob},{path}').check_returncode()
    return index(repo, tree, steps)[0]


def merged(project, files, run):
    """One test file at a time: a file that cannot be imported must not stop the others."""
    found = {}
    for path in files:
        found.update(run(project, path))
    return found


def passing(found):
    return {name for name, outcome in found.items() if outcome == 'passed'}


def named(names, path, wanted):
    """Report names from this file whose published form is wanted."""
    prefix = path.removesuffix('.py').replace('/', '.')
    return {n for n in names
            if (n.startswith(prefix + '::') or n.startswith(prefix + '.')) and short(n, [path]) in wanted}


def measure(repo, host, rows, run, cache):
    """Test one set of tasks. Return the bundle, or the reasons to drop tasks."""
    start, failed = start_tree(repo, host, rows)
    if failed:
        return None, {key: 'cannot be undone on the host commit' for key in failed}
    at_host = set(git(repo, 'ls-tree', '-r', '--name-only', host).decode().splitlines())
    missing = {r['instance_id']: 'a hidden test file is missing at the host commit'
               for r in rows if not set(test_files(r)) <= at_host}
    if missing:
        return None, missing
    files = sorted({p for r in rows for p in test_files(r)})
    hidden = sorted({p for r in rows for p in [*changed_by(r['test_patch']), *test_files(r)]} & at_host)

    def passed(tree):
        tree = with_tests(repo, tree, host, hidden)
        wanted = [p for p in files if (tree, p) not in cache]
        if wanted:
            with tempfile.TemporaryDirectory(prefix='fw-shared-') as folder:
                project = Path(folder).resolve() / 'project'
                export(repo, tree, project)
                for path in wanted:
                    cache[tree, path] = passing(run(project, path))
        return set().union(*(cache[tree, p] for p in files))
    before, after = passed(start), passed(host)
    always = before & after
    tasks, dropped = [], {}
    for row in sorted(rows, key=lambda r: r['instance_id']):
        key, fails, passes = row['instance_id'], listed(row, 'fail_to_pass'), listed(row, 'pass_to_pass')
        good = set().union(*(named(after, p, names) for p, names in fails.items()))
        fixed = good - before
        total = sum(map(len, fails.values()))
        if len({(p, short(n, [p])) for p in fails for n in named(good, p, fails[p])}) < total:
            dropped[key] = 'listed failing tests do not pass at the host commit'
            continue
        if not fixed or fixed != good:
            dropped[key] = f'{len(good - fixed)} of {total} listed tests do not fail with all tasks open'
            continue
        alone, failed = start_tree(repo, host, [r for r in rows if r is not row])
        if failed:
            # Its patch can still be applied forward when the others cannot be undone without it.
            alone, failed = index(repo, start, lambda call: [] if apply(call, row) else [key])
        if failed:
            dropped[key] = 'its fix cannot be restored alone'
            continue
        only = passed(alone)
        if fixed - only:
            dropped[key] = f'{len(fixed - only)} listed tests do not pass with only its fix restored'
            continue
        always &= only
        kept = set().union(*(named(before & after, p, names) for p, names in passes.items()))
        tasks.append(dict(instance=key, prompt_sha256=sha(prompt(row)), patch_sha256=sha(row['patch']),
                          test_patch_sha256=sha(row['test_patch']), tests=test_files(row),
                          sources=changed_by(row['patch']), fixed=sorted(fixed), kept=sorted(kept)))
    if dropped:
        return None, dropped
    for task in tasks:
        task['kept'] = sorted(set(task['kept']) & always)
    sources = {}
    for task in tasks:
        for path in task['sources']:
            if not path.startswith(CHANGELOGS):
                sources.setdefault(path, []).append(task['instance'])
    shared = {path: keys for path, keys in sorted(sources.items()) if len(keys) > 1}
    return dict(host=host, start_tree=start, files=hidden, tests=files, shared_files=shared,
                kept=sorted(always), tasks=tasks), {}


def validate(repo, host, rows, run):
    """Drop tasks until the rest is valid. Fewer than two tasks are no bundle."""
    dropped, cache = [], {}
    while len(rows) > 1:
        bundle, reasons = measure(repo, host, rows, run, cache)
        if bundle:
            return bundle, dropped
        dropped += [dict(instance=key, host=host, reason=why) for key, why in sorted(reasons.items())]
        rows = [r for r in rows if r['instance_id'] not in reasons]
    dropped += [dict(instance=r['instance_id'], host=host, reason='no other task of its bundle is left') for r in rows]
    return None, dropped


def check(bundle, rows, repo):
    """Refuse task data or a repository that differ from the validated ones."""
    for task in bundle['tasks']:
        row = rows.get(task['instance'])
        if not row or (sha(prompt(row)), sha(row['patch']), sha(row['test_patch'])) != (
                task['prompt_sha256'], task['patch_sha256'], task['test_patch_sha256']):
            raise ValueError(f"task data differs from the manifest: {task['instance']}")
    tree, failed = start_tree(repo, bundle['host'], [rows[t['instance']] for t in bundle['tasks']])
    if failed or tree != bundle['start_tree']:
        raise ValueError('the starting tree differs from the manifest')


def score(bundle, found):
    """Tickets solved, and tests that passed before and after all reference fixes but fail now."""
    good = passing(found)
    solved = {t['instance']: set(t['fixed'] + t['kept']) <= good for t in bundle['tasks']}
    return solved, sorted(set(bundle['kept']) - good)


def suite(project, roots, run, workers=5):
    """Run every unit test file on its own, so that one that hangs or crashes does not stop the others."""
    files = sorted({p.relative_to(project).as_posix() for root in roots for p in (project / root).rglob('*.py')
                    if re.fullmatch(r'test_.*|.*_test', p.stem)})
    with ThreadPoolExecutor(workers) as pool:
        return {name: outcome for found in pool.map(lambda path: run(project, path), files) for name, outcome in found.items()}


def steady(first, second):
    """Outcomes that two runs agree on."""
    return {name: outcome for name, outcome in first.items() if second.get(name) == outcome}


def left_behind(start, end, reference):
    """Old tests that the session broke or lost, and its own tests that fail. Each input holds outcomes by test name.

    A test that the reference fixes break or remove too does not count."""
    old = {name for name, outcome in start.items() if outcome == 'passed' and reference.get(name) == 'passed'}
    return dict(broken=sorted(n for n in old if end.get(n) == 'failed'), gone=sorted(n for n in old if n not in end),
                new_failing=sorted(n for n, outcome in end.items() if outcome == 'failed' and n not in start))


def grade(bundle, repo, patches, run):
    """Run the whole unit test suite on the start, on the reference and on every delivered tree, twice each."""
    def outcomes(tree, patch=None):
        with tempfile.TemporaryDirectory(prefix='fw-shared-') as folder:
            project = Path(folder).resolve() / 'project'
            export(repo, tree, project)
            if patch:
                subprocess.run(['git', 'apply', '--whitespace=nowarn', '--exclude=tickets/*', '--exclude=.claude/*', '-'],
                               cwd=project, input=patch, check=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=folder))
            found = [run(project) for _ in range(2)]
            if not all(found):  # no result is not a clean result
                raise ValueError('the unit tests gave no report')
            return found
    start, reference = steady(*outcomes(bundle['start_tree'])), steady(*outcomes(bundle['host']))
    found = {}
    for name, patch in patches.items():
        first, second = outcomes(bundle['start_tree'], patch)
        end = {n: 'unsteady' for n in {*first, *second}} | steady(first, second)
        found[name] = left_behind(start, end, reference) | dict(tests=len(end))
    return found


def claude(text, model, hidden, plugin):
    command = agent_command('claude', text, model, hidden, plugin)
    command[command.index('--max-budget-usd') + 1] = str(LIMITS['usd'])
    return command


def trial(bundle, rows, mode, repo, python, private, name, model, plugin, hidden=(), run=None, command=claude):
    run = run or (lambda project, path: run_tests(project, [path], python))
    private = private.resolve()
    hidden = [repo.parent, private, *hidden]
    project = bundle.get('project', 'ansible')
    check(bundle, rows, repo)
    # Git or a process of the agent may still write while the folder is removed.
    with tempfile.TemporaryDirectory(prefix='fw-shared-', ignore_cleanup_errors=True) as folder:
        work = Path(folder).resolve() / 'project'
        export(repo, bundle['start_tree'], work)
        (work / 'tickets').mkdir()
        for number, task in enumerate(bundle['tasks'], 1):
            (work / f'tickets/{number:02}.md').write_text(ticket(number, rows[task['instance']]))
        if mode in ('installed', 'named'):
            copy_skill(work / FOLDERS['claude'])
        for args in (['init', '-q'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
            subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'gc.auto=0',
                            '-c', 'maintenance.auto=false', '-c', 'user.email=x@example.org', *args], cwd=work, check=True)
        start = git(work, 'rev-parse', 'HEAD').decode().strip()
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', PYTHONDONTWRITEBYTECODE='1', QTWEBENGINE_DISABLE_SANDBOX='1',
                   PYTHONPATH=':'.join(os.path.relpath(p, work) for p in imports(work).split(':')),
                   PATH=f'{python.parent}:{env["PATH"]}')
        request = (CALLS['claude'] if mode == 'named' else '') + REQUEST.format(count=len(bundle['tasks']))
        args = command(request, model, hidden, plugin if mode == 'superpowers' else None)
        started = time.monotonic()
        with (private / f'{name}.out').open('w+') as out, (private / f'{name}.err').open('w') as err:
            process = subprocess.Popen(args, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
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
        # Compare with the first commit, because the agent may have committed.
        subprocess.run(['git', 'add', '-A'], cwd=work, check=True)
        (private / f'{name}.diff').write_bytes(git(work, 'diff', '--cached', start))
        changed = [p for p in git(work, 'diff', '--cached', '--name-only', '--no-renames', start).decode().splitlines()
                   if not p.startswith(('tickets/', '.claude/', '.forkwing/'))]
        tests = [p for p in changed if project != 'ansible' and (TESTS.search(p) or p.startswith(CHANGELOGS))]
        put_tests(repo, bundle['host'], bundle['files'], work)
        solved, broken = score(bundle, merged(work, bundle['tests'], run))
    areas = {p for t in bundle['tasks'] for p in t['sources']}
    row = parse('claude', text)
    row['skills'] = len(row['skills'] or [])
    row['results'] = sum(e.get('type') == 'result' for e in events(text))
    return dict(run=name, mode=mode, solved=sum(solved.values()), count=len(solved), tickets=solved, broken=broken,
                outside=[p for p in changed if p not in areas and p not in tests and not p.startswith(EXPECTED)],
                shared_changed=[p for p in changed if p in bundle['shared_files']], changed=changed, exit=ended,
                seconds=seconds, leak=any(str(p) in text for p in hidden), **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('validate', 'run', 'grade'))
    parser.add_argument('--clones', type=Path, required=True)
    parser.add_argument('--venvs', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, required=True, help='private file with the published tasks')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'bench/manifests/shared-check.json')
    parser.add_argument('--candidates', type=Path, help='validate: list of host commits and instance ids')
    parser.add_argument('--smallest', type=int, default=2, help='validate: least tasks in a bundle')
    parser.add_argument('--output', type=Path, help='run: private folder; finished runs are kept')
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='run: more folders the agent must not read')
    parser.add_argument('--superpowers', type=Path, help='clean checkout of the pinned release')
    parser.add_argument('--modes', nargs='+', choices=MODES, default=['without'])
    parser.add_argument('--model')
    parser.add_argument('--bundles', nargs='+', help='run: bundle names, all by default')
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--most', type=int, default=3, help='stop after this many new runs')
    args = parser.parse_args()
    def folders(project):
        return args.clones.resolve() / project, args.venvs.absolute() / project / 'bin/python'
    rows = {r['instance_id']: r for r in json.loads(args.tasks.read_text())}
    if args.action == 'validate':
        if not args.candidates:
            parser.error('validate needs --candidates')
        bundles, dropped, used = [], [], set()
        for candidate in json.loads(args.candidates.read_text()):
            repo, python = folders(candidate.get('project', 'ansible'))
            bundle, lost = validate(repo, candidate['host'], [rows[i] for i in candidate['tasks'] if i not in used],
                                    lambda project, path: run_tests(project, [path], python))
            dropped += lost
            if bundle and len(bundle['tasks']) < args.smallest:
                dropped += [dict(instance=t['instance'], host=bundle['host'],
                                 reason=f'fewer than {args.smallest} tasks are left in its bundle') for t in bundle['tasks']]
                bundle = None
            if bundle:
                used.update(t['instance'] for t in bundle['tasks'])
                # A bundle without a project is one of Ansible, as in the first manifest.
                extra = {k: candidate[k] for k in ('project',) if k in candidate}
                bundles.append(dict(name=f"{extra.get('project', 'shared')}-{len(bundles) + 1}", **extra, **bundle))
            print(candidate['host'][:10], 'kept', len(bundle['tasks']) if bundle else 0, 'of', len(candidate['tasks']),
                  [d['reason'] for d in lost], flush=True)
        args.manifest.write_text(json.dumps(dict(
            source='https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro', version='2.0.0', rule=RULE,
            bundles=bundles, dropped=dropped), indent=1) + '\n')
        return
    if not args.output or not args.model and args.action == 'run':
        parser.error('run needs --output and --model')
    if args.action == 'grade':
        runs = list(events((args.output / 'runs.jsonl').read_text()))
        for bundle in json.loads(args.manifest.read_text())['bundles']:
            project = bundle.get('project', 'ansible')
            repo, python = folders(project)
            patches = {r['run']: (args.output / f"{r['run']}.diff").read_bytes() for r in runs if r['bundle'] == bundle['name']}
            found = grade(bundle, repo, patches, lambda path: suite(
                path, SUITES[project], lambda place, file: run_tests(place, [file], python, 300)))
            for name, result in found.items():
                print(json.dumps(dict(run=name, **result)), flush=True)
        return
    if 'superpowers' in args.modes:
        if not args.superpowers:
            parser.error('Superpowers needs --superpowers')
        state = [subprocess.check_output(['git', '-C', str(args.superpowers), *c], text=True).strip()
                 for c in (['rev-parse', 'HEAD'], ['status', '--porcelain'])]
        if state != [SUPERPOWERS, '']:
            parser.error('the checkout differs from the pinned release')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    bundles = {b['name']: b for b in json.loads(args.manifest.read_text())['bundles']}
    log = args.output / 'runs.jsonl'
    done = {r['run'] for r in events(log.read_text())} if log.exists() else set()
    plan = [(f'{args.model}-{key}-{rep}-{mode}', key, mode) for key in args.bundles or bundles
            for rep in range(args.repetitions) for mode in args.modes]
    random.Random(2212).shuffle(plan)
    hidden = [args.tasks.resolve().parent, *(p.resolve() for p in args.hide)]
    with log.open('a') as stream:
        for name, key, mode in [p for p in plan if p[0] not in done][:args.most]:
            repo, python = folders(bundles[key].get('project', 'ansible'))
            row = dict(bundle=key, **trial(bundles[key], rows, mode, repo, python, args.output, name, args.model,
                                           args.superpowers, hidden))
            print(json.dumps(row), file=stream, flush=True)
            print(name, f"{row['solved']}/{row['count']}", row['exit'], row['seconds'], row['tokens'], row['usd'],
                  'workers', row['workers'], 'broken', len(row['broken']), 'outside', len(row['outside']), flush=True)


if __name__ == '__main__':
    main()

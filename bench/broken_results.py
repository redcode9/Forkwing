"""Which old tests does a saved result break anywhere in the project? No model runs.

The same tests run for every workflow: the whole unit suite of Ansible, without one file that
stops pytest on Python 3.11 and without the slow network device tests, unless the reference fix
changes that part. Many old tests fail only because others ran before them, so each file with a
failure on the old code also runs alone. Then the check of Forkwing sees each broken result.

python3.11 -m bench.broken_results --clone ANSIBLE --python PYTHON --tasks TASKS... --runs FOLDER... --work FOLDER --output ROWS.jsonl
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

from bench import quality
from bench.real_bugs import export, imports, run_tests
from bench.workflows import ROOT

NETWORK = 'test/units/modules/network'
CRASHES = 'test/units/config/manager/test_find_ini_config_file.py'
MODES = ('without', 'checked', 'named', 'superpowers')


def near(sources):
    """The network test folders that belong to the changed files."""
    return sorted({f'{NETWORK}/{m[1]}' for s in sources if (m := re.search(r'network/([^/]+)/', s))})


def broken(base, reference, now, again):
    """Old tests that fail twice or are gone, but not if the reference fix breaks or removes them too."""
    state = quality.delivered_state(base, now, again, reference)
    return [n for n in state['broken'] if reference.get(n, 'passed') == 'passed']


def test_file(name):
    """'a.test_b.Case::test_c' as the path a/test_b.py"""
    parts = name.removeprefix('::').split('::')[0].split('.')
    last = max((i for i, part in enumerate(parts) if part.startswith('test_')), default=len(parts))
    return '/'.join(parts[:last + 1]) + '.py'


def merge(old, whole, alone):
    """Take a test from the run of its file alone, unless the old code passes it in the whole run."""
    passed = {n for n, o in old.items() if o == 'passed'}
    return {**{n: o for n, o in whole.items() if n in passed or n not in old},
            **{n: o for n, o in alone.items() if n not in passed}}


def sessions(rows, mode):
    """How many tickets each session left broken. A ticket without a grade counts as broken."""
    count = {}
    for row in rows:
        if row['mode'] == mode:
            count[row['run']] = count.get(row['run'], 0) + (row['broken'] != [])
    return sorted(count.values())


def chance(fewer, more):
    """Exact permutation test over sessions: how often would chance alone give `fewer` so few?"""
    splits = [sum(part) for part in combinations([*fewer, *more], len(fewer))]
    return sum(s <= sum(fewer) for s in splits) / len(splits)


def deliver(clone, tree, patch, folder, commit=False):
    """Write a tree with a patch into a folder. For the check the tree becomes a Git commit."""
    export(clone, tree, folder)
    text = ''.join(s['text'] for s in quality.sections(patch) if not s['binary'])
    if commit:
        git = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'gc.auto=0']
        for args in (['init', '-q'], ['add', '-A', '-f'], ['commit', '-q', '-m', 'Start']):
            subprocess.run([*git, *args], cwd=folder, check=True)
    if text:
        subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], cwd=folder, input=text, text=True, check=True,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(folder.parent)))


class Grader:
    def __init__(self, clone, python, work):
        self.clone, self.python, self.work = clone, python, work

    def suite(self, task, name, tree, patch='', again=0):
        """All outcomes: the whole run and, for files with a failure on the old code, the file alone."""
        cache = self.work / f"{task['id']}-{name}-{again}.json"
        if cache.exists():
            return json.loads(cache.read_text())
        with tempfile.TemporaryDirectory(prefix='fw-suite-') as folder:
            project = Path(folder).resolve() / 'p'
            deliver(self.clone, tree, patch, project)
            go = '--continue-on-collection-errors'
            found = run_tests(project, [go, f'--ignore={NETWORK}', f'--ignore={CRASHES}', 'test/units'], self.python, 1800)
            folders = [f for f in near(task['sources']) if (project / f).is_dir()]
            if found and folders:
                more = run_tests(project, [go, *folders], self.python, 1800)
                found = {**found, **more} if more else {}
            base = found if name == 'base' else self.suite(task, 'base', task['base'])['whole']
            files = sorted({test_file(n) for n, o in base.items() if o == 'failed'})
            alone = {}
            for file in files if found else ():
                if (project / file).is_file():
                    alone.update(run_tests(project, [file], self.python, 300))
        found = dict(whole=found, alone=alone)
        cache.write_text(json.dumps(found))
        return found

    def check(self, task, patch, files):
        """Give the check of Forkwing the test files that the agent touched. Does it name the broken files?"""
        touched = [s['path'] for s in quality.sections(patch) if not s['deleted']
                   and re.match(r'test/units/(.*/)?test_[^/]*\.py$', s['path'])]
        with tempfile.TemporaryDirectory(prefix='fw-check-') as folder:
            project = Path(folder).resolve() / 'p'
            deliver(self.clone, task['base'], patch, project, commit=True)
            env = dict(HOME=folder, TMPDIR=folder, PATH=f"{self.python.parent}:{os.environ['PATH']}", LC_ALL='C.UTF-8',
                       PYTHONPATH=imports(project), PYTHONDONTWRITEBYTECODE='1')
            text = subprocess.run(['python3', ROOT / 'skills/forkwing/scripts/check.py', 'python -m pytest -q ' + ' '.join(touched or task['tests'])],
                                  cwd=project, env=env, capture_output=True, text=True).stdout
        new = [line for line in text.splitlines() if line.strip().startswith('new: ')]
        return dict(touched=[f for f in files if f in touched], named=[f for f in files if any(f in line for line in new)])

    def grade(self, job):
        task, mode, run, patch = job
        base = self.suite(task, 'base', task['base'])
        reference = self.suite(task, 'reference', task.get('reference') or task['fix'])
        now = self.suite(task, run, task['base'], patch)
        row = dict(task=task['id'], mode=mode, run=run)
        if not (base['whole'] and reference['whole'] and now['whole']):
            return dict(row, broken=None)
        old = base['whole']
        base, reference, now = (merge(old, **found) for found in (base, reference, now))
        row.update(watched=sum(o == 'passed' for o in base.values()), broken=broken(base, reference, now, now))
        if row['broken']:
            row['broken'] = broken(base, reference, now, merge(old, **self.suite(task, run, task['base'], patch, 1)))
        if row['broken']:
            files = sorted(set(map(test_file, row['broken'])))
            row.update(files=files, check=self.check(task, patch, files))
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('clone', 'python', 'work', 'output'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    for name in ('tasks', 'runs'):
        parser.add_argument(f'--{name}', type=Path, nargs='+', required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    tasks = {t['id']: t for path in args.tasks for t in json.loads(path.read_text())}
    jobs = []
    for folder in args.runs:
        for run in map(json.loads, (folder / 'runs.jsonl').read_text().splitlines()):
            if run['mode'] in MODES:
                patch = (folder / f"{run['run']}.diff").read_text(errors='replace')
                jobs += [(tasks[key], run['mode'], run['run'], quality.of_project(patch, n)) for n, key in enumerate(run['tickets'], 1)]
    grader = Grader(args.clone.resolve(), args.python.absolute(), args.work.resolve())
    with ThreadPoolExecutor(7) as pool:
        # The old code and the reference fix first, so that no two threads grade them at once.
        list(pool.map(lambda t: (grader.suite(t, 'base', t['base']), grader.suite(t, 'reference', t.get('reference') or t['fix'])),
                      {t['id']: t for t, *_ in jobs}.values()))
        rows = list(pool.map(grader.grade, jobs))
    args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for mode in MODES:
        mine = [r for r in rows if r['mode'] == mode and r['broken'] is not None]
        if mine:
            print(mode, f"{sum(bool(r['broken']) for r in mine)} of {len(mine)} broken")
    for other in ('without', 'checked'):
        first, second = (sessions(rows, mode) for mode in ('named', other))
        if first and second:
            print(f'Forkwing {first}, {other} {second}, chance {chance(first, second):.4f}')


if __name__ == '__main__':
    main()

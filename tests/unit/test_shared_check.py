import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from bench import shared_check
from bench.workflows import ROOT

CALC = '''def add(a, b):
    return {add}


# keep
# these
# lines
# apart
# for
# the patches


def mul(a, b):
    return {mul}


def neg(a):
    return -a
'''
CHECK = 'from calc import {name}\n\n\ndef test_{name}():\n    assert {name}(2, 3) == {value}\n\n\ndef test_{name}_zero():\n    assert {name}(0, 0) == 0\n'
# Runs one test file without pytest and prints one result per test.
RUNNER = '''import json, runpy, sys
found = {}
for name, value in runpy.run_path(sys.argv[1]).items():
    if name.startswith('test_'):
        try:
            value()
            found[name] = 'passed'
        except Exception:
            found[name] = 'other'
print(json.dumps(found))
'''
# Fixes only the first ticket, breaks an unrelated function and edits a file outside the tickets.
AGENT = '''import json, pathlib, subprocess
print(json.dumps(dict(type='log', commits=subprocess.check_output(['git', 'rev-list', '--count', '--all']).decode().strip(),
                      tickets=sorted(p.read_text() for p in pathlib.Path('tickets').iterdir()))))
path = pathlib.Path('lib/calc.py')
path.write_text(path.read_text().replace('return a - b', 'return a + b').replace('return -a', 'return a'))
pathlib.Path('README.md').write_text('changed')
subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.org', 'commit', '-qam', 'Partial'], check=True)
print(json.dumps(dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Agent', input={})]))))
print(json.dumps(dict(type='result', total_cost_usd=0.5, modelUsage=dict(m=dict(inputTokens=3, outputTokens=4)))))
'''


def run(project, path):
    done = subprocess.run([sys.executable, '-B', '-c', RUNNER, path], cwd=project, capture_output=True, text=True,
                          env=dict(PYTHONPATH=str(Path(project) / 'lib')))
    if done.returncode:
        return {}
    module = path.removesuffix('.py').replace('/', '.')
    return {f'{module}::{name}': outcome for name, outcome in json.loads(done.stdout).items()}


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                                    '-c', 'core.hooksPath=/dev/null', *args], text=True)


def commit(repo, files):
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'x')
    return git(repo, 'rev-parse', 'HEAD').strip()


def row(repo, name, before, after, fails, passes):
    listed = lambda names: json.dumps([f'test/units/test_{name}.py::{n}' for n in names])
    return dict(instance_id=f'instance-{name}', base_commit=before,
                patch=git(repo, 'diff', before, after, '--', 'lib'), test_patch=git(repo, 'diff', before, after, '--', 'test'),
                problem_statement=f'Problem {name}', requirements='R', interface='I',
                fail_to_pass=listed(fails), pass_to_pass=listed(passes))


class SharedCheckTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.repo = repo = self.folder / 'clones/ansible'
        repo.mkdir(parents=True)
        git(repo, 'init', '-q')
        first = commit(repo, {'lib/calc.py': CALC.format(add='a - b', mul='a + b'), 'lib/other.py': 'X = 1\n',
                              'README.md': 'readme\n'})
        second = commit(repo, {'lib/calc.py': CALC.format(add='a + b', mul='a + b'),
                               'test/units/test_add.py': CHECK.format(name='add', value=5)})
        third = commit(repo, {'lib/calc.py': CALC.format(add='a + b', mul='a * b'),
                              'test/units/test_mul.py': CHECK.format(name='mul', value=6)})
        # This "fix" changes nothing that its test can see.
        self.host = commit(repo, {'lib/other.py': 'X = 1  # tidy\n',
                                  'test/units/test_other.py': 'def test_other():\n    pass\n'})
        self.rows = [row(repo, 'add', first, second, ['test_add'], ['test_add_zero']),
                     row(repo, 'mul', second, third, ['test_mul'], ['test_mul_zero']),
                     row(repo, 'other', third, self.host, ['test_other'], [])]

    def bundle(self):
        return shared_check.validate(self.repo, self.host, self.rows, run)

    def test_the_start_tree_opens_every_task(self):
        tree, failed = shared_check.start_tree(self.repo, self.host, self.rows)
        self.assertEqual(failed, [])
        self.assertEqual(git(self.repo, 'show', f'{tree}:lib/calc.py'), CALC.format(add='a - b', mul='a + b'))
        self.assertNotIn('test_', git(self.repo, 'ls-tree', '-r', '--name-only', tree))
        self.assertEqual(git(self.repo, 'status', '--porcelain'), '')

    def test_a_later_change_nearby_does_not_hide_a_task(self):
        path = 'lib/calc.py'
        self.host = commit(self.repo, {path: (self.repo / path).read_text().replace('# keep', '# kept')})
        tree, failed = shared_check.start_tree(self.repo, self.host, self.rows[:2])
        self.assertEqual(failed, [])
        self.assertEqual(git(self.repo, 'show', f'{tree}:{path}'),
                         CALC.format(add='a - b', mul='a + b').replace('# keep', '# kept'))

    def test_a_task_that_conflicts_leaves_the_others_undone(self):
        path = 'lib/calc.py'
        self.host = commit(self.repo, {path: (self.repo / path).read_text().replace('return a + b', 'return b + a')})
        tree, failed = shared_check.start_tree(self.repo, self.host, self.rows[:2])
        self.assertEqual(failed, ['instance-add'])
        self.assertEqual(git(self.repo, 'show', f'{tree}:{path}'), CALC.format(add='b + a', mul='a + b'))

    def test_validation_keeps_tasks_whose_tests_prove_them(self):
        bundle, dropped = self.bundle()
        self.assertEqual([t['instance'] for t in bundle['tasks']], ['instance-add', 'instance-mul'])
        self.assertEqual(bundle['shared_files'], {'lib/calc.py': ['instance-add', 'instance-mul']})
        self.assertEqual([d['instance'] for d in dropped], ['instance-other'])
        self.assertIn('do not fail', dropped[0]['reason'])
        self.assertEqual(bundle['tasks'][0]['fixed'], ['test.units.test_add::test_add'])
        self.assertEqual(bundle['tasks'][0]['kept'], ['test.units.test_add::test_add_zero'])
        self.assertEqual(len(bundle['kept']), 2)
        text = json.dumps(bundle)
        for secret in ('Problem add', 'return a', 'diff --git'):
            self.assertNotIn(secret, text)

    def test_a_task_that_needs_another_fix_is_dropped(self):
        self.rows[1]['test_patch'] = self.rows[1]['test_patch'].replace('== 6', '== 6 and add(2, 3) == 5').replace(
            'from calc import mul', 'from calc import mul, add')
        path = 'test/units/test_mul.py'
        text = (self.repo / path).read_text().replace('== 6', '== 6 and add(2, 3) == 5').replace(
            'from calc import mul', 'from calc import mul, add')
        self.host = commit(self.repo, {path: text})
        self.rows[1]['test_patch'] = git(self.repo, 'diff', f'{self.host}~3', self.host, '--', path)
        bundle, dropped = self.bundle()
        self.assertIn('instance-mul', [d['instance'] for d in dropped])
        self.assertIsNone(bundle)  # One task is left.

    def test_a_run_scores_tickets_regressions_and_stray_edits(self):
        bundle, _ = self.bundle()
        output = self.folder / 'output'
        output.mkdir()
        calls = []

        def command(prompt, model, hidden, plugin):
            calls.append((prompt, hidden))
            return [sys.executable, '-c', AGENT]
        rows = {r['instance_id']: r for r in self.rows}
        found = shared_check.trial(bundle, rows, 'without', self.repo, Path(sys.executable), output, 'one', 'm', None,
                                   [self.folder / 'secret'], run, command)
        self.assertEqual((found['solved'], found['count']), (1, 2))
        self.assertEqual(list(found['tickets'].values()), [True, False])
        self.assertEqual(found['broken'], [])
        self.assertEqual(found['outside'], ['README.md'])
        self.assertEqual((found['workers'], found['tokens'], found['usd'], found['exit']), (1, 7, .5, 0))
        self.assertEqual(found['shared_changed'], ['lib/calc.py'])
        self.assertEqual(calls[0][0], shared_check.REQUEST.format(count=2))
        self.assertIn(self.folder / 'secret', calls[0][1])
        self.assertIn(output, calls[0][1])
        log = json.loads((output / 'one.out').read_text().splitlines()[0])
        self.assertEqual(log['commits'], '1')  # No history that shows a fix.
        self.assertEqual(len(log['tickets']), 2)
        self.assertIn('Problem add', log['tickets'][0])

    def test_another_project_uses_its_own_layout(self):
        bundle, _ = self.bundle()
        output = self.folder / 'output'
        output.mkdir()
        agent = '''import json, os, pathlib
print(json.dumps(dict(type='log', path=os.environ['PYTHONPATH'])))
for name in ('tests/unit/test_new.py', 'pkg/tests/test_new.py', 'doc/changelog.asciidoc', 'pkg/test/plugin.py', 'README.md'):
    pathlib.Path(name).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(name).write_text('new')
'''
        rows = {r['instance_id']: r for r in self.rows}
        found = shared_check.trial({**bundle, 'project': 'calc'}, rows, 'without', self.repo, Path(sys.executable), output,
                                   'one', 'm', None, run=run, command=lambda *args: [sys.executable, '-c', agent])
        self.assertEqual(found['outside'], ['README.md', 'pkg/test/plugin.py'])
        log = json.loads((output / 'one.out').read_text().splitlines()[0])
        self.assertEqual(log['path'], '.')

    def validate_calc(self, candidates, *more):
        """Run the validate command on a project called calc."""
        self.repo.rename(self.repo.parent / 'calc')
        tasks, listing, manifest = (self.folder / n for n in ('tasks.json', 'candidates.json', 'manifest.json'))
        tasks.write_text(json.dumps(self.rows))
        listing.write_text(json.dumps([dict(project='calc', host=self.host, tasks=[r['instance_id'] for r in self.rows])]
                                      * candidates))
        used = []

        def tested(project, tests, python):
            used.append(python)
            return run(project, tests[0])
        args = ['shared_check', 'validate', '--clones', str(self.repo.parent), '--venvs', str(self.folder / 'venvs'),
                '--tasks', str(tasks), '--candidates', str(listing), '--manifest', str(manifest), *more]
        with mock.patch.object(sys, 'argv', args), mock.patch.object(shared_check, 'run_tests', tested), \
                contextlib.redirect_stdout(io.StringIO()):
            shared_check.main()
        return json.loads(manifest.read_text()), used

    def test_candidates_of_another_project_are_validated_in_its_clone(self):
        manifest, used = self.validate_calc(2)
        bundle, = manifest['bundles']  # A ticket is used once, so the repeated candidate gives no second bundle.
        self.assertEqual((bundle['name'], bundle['project']), ('calc-1', 'calc'))
        self.assertEqual(set(used), {self.folder / 'venvs/calc/bin/python'})

    def test_a_bundle_below_the_smallest_size_is_dropped(self):
        manifest, _ = self.validate_calc(1, '--smallest', '3')
        self.assertEqual(manifest['bundles'], [])
        self.assertEqual([d['reason'] for d in manifest['dropped'] if d['instance'] != 'instance-other'],
                         ['fewer than 3 tasks are left in its bundle'] * 2)

    def test_every_bundle_is_graded(self):
        output, manifest = self.folder / 'graded', self.folder / 'two.json'
        output.mkdir()
        names = ('calc-1', 'calc-2')
        manifest.write_text(json.dumps(dict(bundles=[dict(name=n, project='openlibrary') for n in names])))
        (output / 'runs.jsonl').write_text(''.join(json.dumps(dict(run=f'run-{n}', bundle=n)) + '\n' for n in names))
        for name in names:
            (output / f'run-{name}.diff').write_bytes(b'')
        args = ['shared_check', 'grade', '--clones', 'c', '--venvs', 'v', '--tasks', str(self.folder / 'none'),
                '--manifest', str(manifest), '--output', str(output)]
        (self.folder / 'none').write_text('[]')
        shown = io.StringIO()
        with mock.patch.object(sys, 'argv', args), contextlib.redirect_stdout(shown), \
                mock.patch.object(shared_check, 'grade', lambda bundle, repo, patches, run: {n: {} for n in patches}):
            shared_check.main()
        self.assertEqual([json.loads(line)['run'] for line in shown.getvalue().splitlines()], ['run-calc-1', 'run-calc-2'])

    def test_the_grade_names_what_a_session_left_behind(self):
        start = dict(a='passed', b='passed', c='passed', d='passed', e='failed')
        reference = dict(a='passed', b='passed', c='passed', e='failed')
        end = dict(a='failed', c='unsteady', e='failed', f='failed', g='passed')
        self.assertEqual(shared_check.left_behind(start, end, reference),
                         dict(broken=['a'], gone=['b'], new_failing=['f']))  # the reference removes d too

    def test_the_grade_runs_the_delivered_tree_and_ignores_unsteady_tests(self):
        bundle, _ = self.bundle()
        patch = b"""diff --git a/new.txt b/new.txt
new file mode 100644
--- /dev/null
+++ b/new.txt
@@ -0,0 +1 @@
+x
diff --git a/tickets/01.md b/tickets/01.md
--- a/tickets/01.md
+++ b/tickets/01.md
@@ -1 +1 @@
-old
+new
"""
        count = []

        def suite(project):
            count.append(project)
            return dict(old='failed' if (project / 'new.txt').exists() else 'passed',
                        shaky='passed' if len(count) % 2 else 'failed')
        found = shared_check.grade(bundle, self.repo, dict(one=patch, two=b''), suite)
        self.assertEqual({k: v['broken'] for k, v in found.items()}, dict(one=['old'], two=[]))
        self.assertEqual(found['one']['new_failing'], [])
        self.assertEqual(len(count), 8)

    def test_the_suite_runs_every_test_file_on_its_own(self):
        for name in ('t/test_a.py', 't/sub/b_test.py', 't/helper.py', 'other/test_c.py'):
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_text('')
        found = shared_check.suite(self.folder, ['t'], lambda project, path: {} if 'sub' in path else {path: 'passed'})
        self.assertEqual(found, {'t/test_a.py': 'passed'})

    def test_a_suite_without_a_report_is_never_clean(self):
        bundle, _ = self.bundle()
        with self.assertRaisesRegex(ValueError, 'no report'):
            shared_check.grade(bundle, self.repo, dict(one=b''), lambda project: {})

    def test_a_broken_test_counts_even_outside_the_ticket_tests(self):
        bundle, _ = self.bundle()
        found = {name: 'passed' for name in bundle['kept']}
        first = bundle['kept'][0]
        solved, broken = shared_check.score(bundle, {**found, first: 'other'})
        self.assertEqual(broken, [first])
        self.assertFalse(any(solved.values()))

    def test_changed_task_data_is_refused(self):
        bundle, _ = self.bundle()
        rows = {r['instance_id']: dict(r) for r in self.rows}
        shared_check.check(bundle, rows, self.repo)
        rows['instance-add']['requirements'] = 'other'
        with self.assertRaises(ValueError):
            shared_check.check(bundle, rows, self.repo)

    def test_the_published_bundles_are_complete(self):
        for path in ('shared-check.json', 'shared-check-2.json'):
            manifest = json.loads((ROOT / 'bench/manifests' / path).read_text())
            for bundle in manifest['bundles']:
                self.assertGreater(len(bundle['tasks']), 1)
                self.assertEqual(len(bundle['start_tree']), 40)
                for task in bundle['tasks']:
                    self.assertTrue(task['fixed'] and task['tests'] and task['sources'])
                    self.assertEqual(len(task['patch_sha256']), 64)
            self.assertNotIn('diff --git', json.dumps(manifest))

    def test_the_request_names_no_workflow(self):
        for word in ('agent', 'parallel', 'orkwing', 'uperpowers', 'worker', 'split'):
            self.assertNotIn(word, shared_check.REQUEST)


if __name__ == '__main__':
    unittest.main()

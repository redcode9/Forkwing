import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from bench import interrupt_check as check
from bench.real_bugs import git

# Stands in for a paid agent. The first session solves four tickets, starts a fifth and hangs.
# It leaves two children, one in its own session, that would change the tree later.
FIRST = r'''
import pathlib, subprocess, sys, time
for number in range(1, 5):
    pathlib.Path(f'project-{number:02}/answer.txt').write_text('good')
late = "import pathlib, time; time.sleep(30); pathlib.Path('project-08/answer.txt').write_text('late')"
pids = [subprocess.Popen([sys.executable, '-c', late], start_new_session=own).pid for own in (False, True)]
pathlib.Path(sys.argv[1]).write_text(' '.join(map(str, pids)))
# The fifth change is last, so that the stop cannot come before the children exist.
pathlib.Path('project-05/answer.txt').write_text('half')
time.sleep(60)
'''
# The second session finishes the rest, but breaks one finished ticket and edits another.
SECOND = r'''
import json, pathlib
for number in range(5, 9):
    pathlib.Path(f'project-{number:02}/answer.txt').write_text('good')
pathlib.Path('project-01/answer.txt').write_text('bad')
pathlib.Path('project-02/note.txt').write_text('extra')
use = dict(inputTokens=1, outputTokens=2, cacheReadInputTokens=3, cacheCreationInputTokens=4)
print(json.dumps(dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Agent', input={})]))))
print(json.dumps(dict(type='result', total_cost_usd=0.5, modelUsage=dict(m=use))))
'''


def outcomes(project, tests, python):
    assert (project / 'test_hidden.py').is_file()
    return {'t': 'passed' if (project / 'answer.txt').read_text() == 'good' else 'other'}


def alive(pid):
    state = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(state) and not state.startswith('Z')


class InterruptCheckTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.clones, self.private = self.root / 'clones', self.root / 'private'
        repo = self.clones / 'ansible'
        repo.mkdir(parents=True)
        self.private.mkdir()

        def commit(name, text):
            (repo / name).write_text(text)
            for args in (['add', '-A'], ['commit', '-q', '-m', name]):
                git(repo, '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'core.hooksPath=/dev/null', *args)
            return git(repo, 'rev-parse', 'HEAD').decode().strip()
        git(repo, 'init', '-q')
        base = commit('answer.txt', 'bad')
        fix = commit('test_hidden.py', 'secret')
        self.tasks = {f't{i}': dict(base=base, fix=fix, files=['test_hidden.py'], tests=['test_hidden.py'],
                                    fixed=['t'], kept=[], prompt=f'Task {i}') for i in range(8)}
        self.ids = sorted(self.tasks)
        self.pids = self.root / 'pids'
        patch = mock.patch('bench.backlog_check.run_tests', outcomes)
        patch.start()
        self.addCleanup(patch.stop)

    def interrupt(self, code=FIRST):
        fake = [sys.executable, '-c', code, str(self.pids)]
        with mock.patch.object(check, 'command', lambda *args, **kwargs: fake):
            return check.interrupt(self.ids, self.tasks, self.clones, self.root / 'venvs', self.private, 'group', 'm')

    def resume(self, state, mode, code=SECOND):
        seen = {}

        def fake(prompt, *args, **kwargs):
            seen['prompt'] = prompt
            return [sys.executable, '-c', code]
        with mock.patch.object(check, 'command', fake):
            row = check.resume(state, mode, self.tasks, self.clones, self.root / 'venvs', self.private,
                               f'group-{mode}', 'm', None)
        return row, seen['prompt']

    def test_the_stop_kills_every_process_and_keeps_the_tree(self):
        state = self.interrupt()
        self.assertTrue(state['reached'])
        self.assertTrue(state['usable'])
        self.assertLess(state['seconds'], 30)
        self.assertEqual(list(state['tickets'].values()), ['done'] * 4 + ['partial'] + ['untouched'] * 3)
        for pid in map(int, self.pids.read_text().split()):
            self.assertFalse(alive(pid))
        tree = self.private / 'state-group/work'
        self.assertEqual((tree / 'project-05/answer.txt').read_text(), 'half')
        # Scoring must not leave the hidden tests where the next session can read them.
        self.assertEqual(list(tree.rglob('test_hidden.py')), [])

    def test_every_arm_gets_the_same_tree_and_is_scored_per_ticket(self):
        state = self.interrupt()
        for mode in ('without', 'named'):
            row, prompt = self.resume(state, mode)
            self.assertEqual(row['start'], state['tree'])
            self.assertEqual(row['tickets']['t0'], dict(at_stop='done', solved=False, edited=1))
            self.assertEqual(row['tickets']['t1'], dict(at_stop='done', solved=True, edited=1))
            self.assertEqual(row['tickets']['t2'], dict(at_stop='done', solved=True, edited=0))
            self.assertEqual(row['tickets']['t4']['at_stop'], 'partial')
            self.assertEqual((row['solved'], row['broken'], row['edited_done']), (7, 1, 2))
            self.assertEqual((row['tokens'], row['usd'], row['workers'], row['exit']), (10, 0.5, 1, 0))
            self.assertFalse(row['leak'])
            self.assertEqual(prompt.startswith('/forkwing '), mode == 'named')

    def test_the_restored_tree_shows_the_same_changes_in_every_arm(self):
        state = self.interrupt()
        code = ('import pathlib, subprocess\n'
                "status = subprocess.check_output(['git', 'status', '--porcelain'])\n"
                "print(status.decode())\n"
                "print('skill', pathlib.Path('.claude/skills/forkwing/SKILL.md').is_file())")
        seen = {}
        for mode in ('without', 'named'):
            self.resume(state, mode, code)
            seen[mode] = (self.private / f'group-{mode}.out').read_text()
        self.assertEqual(seen['without'].replace('skill False', ''), seen['named'].replace('skill True', ''))
        self.assertIn('skill True', seen['named'])
        self.assertIn('project-05/answer.txt', seen['named'])

    def test_a_session_that_ends_before_the_stop_gives_no_state(self):
        state = self.interrupt('pass')
        self.assertFalse(state['reached'])
        self.assertFalse(state['usable'])

    def test_a_usable_state_has_finished_half_done_and_untouched_tickets(self):
        self.assertTrue(check.usable(dict(a='done', b='done', c='partial', d='untouched', e='untouched')))
        for tickets in (dict(a='done', c='partial', d='untouched', e='untouched'),
                        dict(a='done', b='done', d='untouched', e='untouched'),
                        dict(a='done', b='done', c='partial', d='untouched')):
            self.assertFalse(check.usable(tickets))

    def test_the_request_names_no_workflow(self):
        for word in ('agent', 'parallel', 'worker', 'orkwing', 'uperpowers'):
            self.assertNotIn(word, check.REQUEST.lower())
        self.assertIn('interrupted', check.REQUEST)

    def test_only_the_first_session_cannot_start_agents(self):
        first, second = (check.command('x', 'm', [self.clones], None, alone=alone) for alone in (True, False))
        self.assertEqual(first, [*second, 'Agent', 'Task'])
        self.assertEqual(second[second.index('--max-budget-usd') + 1], '12')

    @unittest.skipUnless(Path('/private/tmp').is_dir(), 'the check runs on macOS')
    def test_the_next_session_finds_no_output_of_the_last_one(self):
        with mock.patch.dict(os.environ, HOME=str(self.root)), check.folder('leftover', self.private) as work:
            old = check.leftovers(work)
            self.assertNotRegex(old[0].name, '[^A-Za-z0-9-]')
            for path in old:
                path.mkdir(parents=True)
                (path / 'worker.output').write_text('an answer')
        self.assertFalse(any(path.exists() for path in (*old, work.parent)))


if __name__ == '__main__':
    unittest.main()

import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from bench import backlog_check
from bench.backlog_check import REQUEST, bundles, ticket
from bench.real_bugs import PROMPT


class BacklogCheckTests(unittest.TestCase):
    def test_each_task_appears_once_and_seeds_differ(self):
        tasks = {f't{i}': {} for i in range(20)}
        first = bundles(tasks, 10, 1)
        self.assertEqual([len(b) for b in first], [10, 10])
        self.assertEqual(sorted(sum(first, [])), sorted(tasks))
        self.assertEqual(first, bundles(tasks, 10, 1))
        self.assertNotEqual(first, bundles(tasks, 10, 2))

    def test_a_bundle_never_mixes_projects(self):
        tasks = {f't{i}': dict(project='ab'[i % 2]) for i in range(24)}
        found = bundles(tasks, 5, 1)
        self.assertEqual(len(found), 4)
        for ids in found:
            self.assertEqual(len({tasks[k]['project'] for k in ids}), 1)

    def test_the_interpreter_stays_readable_and_the_rest_is_hidden(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name in ('clones', 'venvs/a/bin', 'python/bin', 'answers', 'private/run'):
                (root / name).mkdir(parents=True)
            (root / 'python/bin/python3').touch()
            (root / 'venvs/a/bin/python').symlink_to(root / 'python/bin/python3')
            hidden = backlog_check.secrets(root / 'clones', root / 'venvs', root / 'private/run')
            self.assertIn(root / 'answers', hidden)
            self.assertIn(root / 'clones', hidden)
            self.assertNotIn(root / 'python', hidden)
            self.assertNotIn(root / 'venvs', hidden)

    def test_a_ticket_keeps_the_task_and_names_its_folder(self):
        text = ticket(3, dict(prompt=PROMPT.replace('issue', 'task').strip() + '\n\nTitle\n\nBody'))
        self.assertEqual(text, '# Ticket 03\n\nProject folder: `project-03`\n\nTitle\n\nBody\n')

    def test_the_request_names_no_workflow(self):
        for word in ('agent', 'parallel', 'orkwing', 'uperpowers'):
            self.assertNotIn(word, REQUEST)

    def test_idle_counts_only_time_in_which_nothing_runs(self):
        def at(minute, kind='assistant', **more):
            return dict(type=kind, timestamp=f'2026-12-23T00:{minute:02}:00.000Z', **more)

        def message(*content):
            return dict(message=dict(content=list(content)))

        lines = [at(0, **message(dict(type='tool_use', id='a', name='Bash', input={}))),
                 at(5, 'user', **message(dict(type='tool_result', tool_use_id='a', content=''))),  # a slow tool
                 dict(type='system', subtype='task_started', task_id='t'),
                 at(15, **message(dict(type='text', text='An agent works'))),
                 dict(type='system', subtype='task_notification', task_id='t'),
                 at(16, **message(dict(type='text', text='Done'))),
                 at(26, 'user', message=dict(content='The timer rang'))]
        self.assertEqual(backlog_check.idle('\n'.join(map(json.dumps, lines))), 600)

    def test_a_session_cannot_read_or_write_next_to_the_clones(self):
        with tempfile.TemporaryDirectory() as folder:
            top = Path(folder).resolve()
            for name in ('lab/repos', 'lab/venvs', 'lab/old-copy', 'out/run'):
                (top / name).mkdir(parents=True)
            hidden = backlog_check.secrets(top / 'lab/repos', top / 'lab/venvs', top / 'out/run')
            self.assertEqual({str(p.relative_to(top)) for p in hidden}, {'lab/repos', 'lab/old-copy', 'out', 'out/run'})
            command = backlog_check.bounded('x', 'm', hidden, None)
            files = json.loads(command[command.index('--settings') + 1])['sandbox']['filesystem']
            self.assertIn(str(top / 'lab'), files['denyWrite'])
            self.assertNotIn(str(top / 'lab/venvs'), files['denyRead'])

    def test_trial_copy_of_the_skill_has_the_check_script_and_no_other_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            root, work = Path(folder) / 'root', Path(folder) / 'work'
            (root / 'skills/forkwing/scripts').mkdir(parents=True)
            for name in ('SKILL.md', 'scripts/check.py', 'scripts/other.py'):
                (root / 'skills/forkwing' / name).write_text('x')
            with patch('bench.hosted_check.ROOT', root):
                backlog_check.add_skill(work)
            found = sorted(p.name for p in work.rglob('*') if p.is_file())
            self.assertEqual(found, ['SKILL.md', 'check.py'])


if __name__ == '__main__':
    unittest.main()

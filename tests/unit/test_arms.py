import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from bench import arm_check, arms, backlog_check

FAKE = '''
import json, os, pathlib, subprocess
pathlib.Path('change.txt').write_text('x')
subprocess.run(['git', 'add', '-A'], check=True)
subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.org', 'commit', '-q', '-m', 'w'], check=True)
print(json.dumps(dict(type='system', subtype='init', skills=['demo:go'], seen=os.environ.get('DEMO_STATE'))))
print(json.dumps(dict(type='result', total_cost_usd=0.1, permission_denials=[{}], modelUsage={})))
'''


def git(folder, *args):
    return subprocess.check_output(['git', '-C', str(folder), '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                                    '-c', 'core.hooksPath=/dev/null', *args], text=True).strip()


def checkout(folder):
    (folder / '.claude-plugin').mkdir(parents=True)
    (folder / '.claude-plugin/plugin.json').write_text('{"name": "demo"}')
    (folder / '.gitignore').write_text('cache/\n')
    git(folder, 'init', '-q')
    git(folder, 'add', '-A')
    git(folder, 'commit', '-q', '-m', 'Start')
    return dict(folder=folder.name, commit=git(folder, 'rev-parse', 'HEAD'), plugin='demo', prefix='/demo:go ',
                env={'DEMO_STATE': '{state}'})


class Case(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        self.source = self.root / 'demo'
        patch = mock.patch.dict(arms.ARMS, {'demo': checkout(self.source)})
        patch.start()
        self.addCleanup(patch.stop)


class ManifestTests(unittest.TestCase):
    def test_every_arm_is_pinned_and_named(self):
        for name, arm in arms.ARMS.items():
            with self.subTest(name):
                self.assertRegex(arm['commit'], r'^[0-9a-f]{40}$')
                for key in ('source', 'ref', 'licence', 'folder', 'plugin', 'prefix_source'):
                    self.assertTrue(arm[key])
                self.assertEqual(arm['load'], 'plugin')
                if arm['prefix']:
                    self.assertTrue(arm['prefix'].startswith(f"/{arm['plugin']}:") and arm['prefix'].endswith(' '))

    def test_superpowers_keeps_its_pin_and_gets_no_prefix(self):
        from bench.hosted_check import SUPERPOWERS
        self.assertEqual(arms.ARMS['superpowers']['commit'], SUPERPOWERS)
        self.assertEqual((arms.ARMS['superpowers']['prefix'], arms.ARMS['superpowers']['env']), ('', {}))


class VerifyTests(Case):
    def test_a_copy_has_the_files_and_no_history(self):
        target = arms.prepare('demo', self.source, self.root / 'copy')
        self.assertTrue((target / '.claude-plugin/plugin.json').is_file())
        self.assertFalse((target / '.git').exists())

    def test_refuses_another_commit(self):
        arms.ARMS['demo']['commit'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'commit'):
            arms.verify('demo', self.source)

    def test_refuses_changed_new_and_ignored_files(self):
        for path in ('.claude-plugin/plugin.json', 'new.py', 'cache/x'):
            with self.subTest(path):
                (self.source / path).parent.mkdir(exist_ok=True)
                (self.source / path).write_text('changed')
                with self.assertRaisesRegex(ValueError, 'clean'):
                    arms.verify('demo', self.source)
                git(self.source, 'checkout', '-q', '--', '.')
                git(self.source, 'clean', '-qfdx')

    def test_refuses_a_folder_inside_another_repository(self):
        inner = self.source / 'skills'
        inner.mkdir()
        with self.assertRaisesRegex(ValueError, 'repository'):
            arms.verify('demo', inner)


class TrialTests(Case):
    def run_trial(self, mode):
        seen = {}
        real = backlog_check.agent_command

        def fake(host, prompt, model, hidden=(), plugin=None):
            seen.update(prompt=prompt, plugin=plugin, command=real(host, prompt, model, hidden, plugin),
                        files=plugin and sorted(p.name for p in plugin.iterdir()))
            # The real arguments follow the script, so that later changes to them still work.
            return [sys.executable, '-c', FAKE, *seen['command']]
        private = self.root / f'private-{mode}'
        private.mkdir()
        tasks = {'t': dict(base='a', fix='b', files=[], tests=[], prompt='Title')}

        def export(repo, commit, target):
            target.mkdir(parents=True)
            (target / 'a.py').write_text('')
        with mock.patch.multiple(backlog_check, agent_command=fake, export=export, put_tests=lambda *a: None,
                                 run_tests=lambda *a: {}, verdict=lambda *a: (set(), set())):
            row = backlog_check.trial(['t'], mode, tasks, self.root / 'clones', self.root / 'venvs', private, 'run',
                                      'model', self.source if mode in arms.ARMS else None)
        return row, seen, (private / 'run.diff').read_text()

    def test_an_arm_gets_its_prefix_a_clean_copy_and_the_same_limits(self):
        row, seen, diff = self.run_trial('demo')
        _, plain, _ = self.run_trial('without')
        self.assertEqual(seen['prompt'], '/demo:go ' + plain['prompt'])
        self.assertEqual(seen['files'], ['.claude-plugin', '.gitignore'])
        self.assertNotEqual(seen['plugin'], self.source)
        at = seen['command'].index('--plugin-dir')
        rest = seen['command'][:at] + seen['command'][at + 2:]
        rest[2] = plain['prompt']
        self.assertEqual(len(rest), len(plain['command']))
        for flag in ('--permission-mode', '--allowedTools', '--max-budget-usd', '--disallowedTools', '--model'):
            self.assertEqual(rest[rest.index(flag) + 1], plain['command'][plain['command'].index(flag) + 1])
        self.assertEqual((row['mode'], row['arm_commit'], row['denied'], row['solved']),
                         ('demo', arms.ARMS['demo']['commit'], 1, 1))

    def test_work_the_agent_committed_stays_in_the_record(self):
        row, _, diff = self.run_trial('without')
        self.assertIn('change.txt', diff)
        self.assertEqual(row['unmerged'], 0)
        self.assertIsNone(row['arm_commit'])

    def test_the_state_folder_is_outside_the_project(self):
        env = arms.environment('demo', Path('/x/state'), {'A': '1'})
        self.assertEqual(env, {'A': '1', 'DEMO_STATE': '/x/state'})
        self.assertEqual(arms.environment('without', Path('/x'), {'A': '1'}), {'A': '1'})


class ActivationTests(Case):
    def check(self, init):
        output = '\n'.join(json.dumps(e) for e in (dict(type='system', subtype='init', **init),
                                                   dict(type='result', total_cost_usd=0.02)))
        return arm_check.summary('demo', output)

    def test_needs_the_plugin_its_skills_and_the_command(self):
        good = dict(plugins=[dict(name='demo')], skills=['demo:go'], slash_commands=['demo:go'])
        self.assertTrue(self.check(good)['active'])
        for missing in ('plugins', 'skills', 'slash_commands'):
            with self.subTest(missing):
                self.assertFalse(self.check({**good, missing: []})['active'])

    def test_the_call_is_cheap_and_has_no_prefix(self):
        command = arm_check.check_command(self.source)
        self.assertNotIn('demo:go', command[2])
        self.assertEqual(command[command.index('--max-budget-usd') + 1], '0.05')
        self.assertEqual(command[command.index('--model') + 1], 'claude-haiku-5-5')
        self.assertIn('--plugin-dir', command)


if __name__ == '__main__':
    unittest.main()

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench.real_bugs import agent_command, compare, export, foreign, short, verdict
from bench.workflows import ROOT


class RealBugTests(unittest.TestCase):
    def test_only_tests_that_change_prove_the_fix(self):
        before = dict(a='passed', b='other', d='passed')
        after = dict(a='passed', b='passed', c='passed', d='other')
        self.assertEqual(compare(before, after), (['b', 'c'], ['a']))
        task = dict(fixed=['b', 'c'], kept=['a'])
        self.assertEqual(verdict(task, after), ([], []))
        self.assertEqual(verdict(task, {}), (['b', 'c'], ['a']))

    def test_report_names_match_published_names(self):
        tests = ['test/units/a/test_b.py']
        self.assertEqual(short('test.units.a.test_b::test_x[1.2]', tests), 'test_x[1.2]')
        self.assertEqual(short('test.units.a.test_b.TestC::test_x', tests), 'TestC.test_x')

    def test_the_agent_cannot_look_up_the_fix(self):
        claude = agent_command('claude', 'x', None)
        self.assertEqual(claude[claude.index('--disallowedTools'):], ['--disallowedTools', 'WebFetch', 'WebSearch'])
        claude = agent_command('claude', 'x', None, [Path('/clones')])
        settings = json.loads(claude[claude.index('--settings') + 1])
        self.assertEqual(settings['sandbox']['filesystem']['denyRead'][0], '/clones')
        self.assertEqual(settings['sandbox']['network']['allowedDomains'], [])
        self.assertTrue(settings['sandbox']['enabled'])
        self.assertEqual(settings['permissions']['deny'], ['Read(//clones/**)'])
        codex = agent_command('codex', 'x', None)
        self.assertEqual(codex[:4], ['codex', 'exec', '-c', 'web_search="disabled"'])
        with tempfile.TemporaryDirectory() as name:
            repo, target = Path(name) / 'repo', Path(name) / 'copy'
            for args in (['init', '-q', str(repo)], ['-C', str(repo), '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                         '-c', 'core.hooksPath=/dev/null', 'commit', '-q', '--allow-empty', '-m', 'x']):
                subprocess.run(['git', *args], check=True)
            export(repo, 'HEAD', target)
            self.assertEqual(list(target.iterdir()), [])

    def test_a_session_cannot_touch_the_files_of_other_sessions(self):
        with tempfile.TemporaryDirectory() as name:
            for i, file in enumerate(('s', '-project', *(f'old-{n}' for n in range(5)), *(f'new-{n}' for n in range(300)))):
                (Path(name) / file).mkdir()
                os.utime(Path(name) / file, (i, i))
            found = foreign([Path(name), Path(name) / 'missing'])
            self.assertEqual(found[:2], [f'{name}/s', f'{name}/-*'])
            self.assertEqual(sorted(found[2:]), sorted(f'{name}/new-{n}' for n in range(300)))
            with patch('bench.hosted_check.SHARED', [Path(name)]):
                claude = agent_command('claude', 'x', None, [Path('/clones')])
            files = json.loads(claude[claude.index('--settings') + 1])['sandbox']['filesystem']
            for kind in ('denyRead', 'denyWrite'):
                self.assertLessEqual(set(found), set(files[kind]))

    def test_the_published_list_is_complete(self):
        first, second, third = (json.loads((ROOT / f'bench/manifests/{n}.json').read_text())['tasks']
                         for n in ('real-bugs', 'real-bugs-2', 'swe-bench-pro'))
        self.assertEqual((len(first), len(second), len(third)), (10, 25, 20))
        for task in first + second + third:
            self.assertTrue(task['fixed'] and task['tests'] and task['sources'])
            self.assertEqual(len(task['prompt_sha256']), 64)
            self.assertNotIn('prompt', task)


if __name__ == '__main__':
    unittest.main()

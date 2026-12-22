import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from bench.real_bugs import agent_command, compare, export, verdict
from bench.workflows import ROOT


class RealBugTests(unittest.TestCase):
    def test_only_tests_that_change_prove_the_fix(self):
        before = dict(a='passed', b='other', d='passed')
        after = dict(a='passed', b='passed', c='passed', d='other')
        self.assertEqual(compare(before, after), (['b', 'c'], ['a']))
        task = dict(fixed=['b', 'c'], kept=['a'])
        self.assertEqual(verdict(task, after), ([], []))
        self.assertEqual(verdict(task, {}), (['b', 'c'], ['a']))

    def test_the_agent_cannot_look_up_the_fix(self):
        claude = agent_command('claude', 'x', None)
        self.assertEqual(claude[claude.index('--disallowedTools'):], ['--disallowedTools', 'WebFetch', 'WebSearch'])
        codex = agent_command('codex', 'x', None)
        self.assertEqual(codex[:4], ['codex', 'exec', '-c', 'web_search="disabled"'])
        with tempfile.TemporaryDirectory() as name:
            repo, target = Path(name) / 'repo', Path(name) / 'copy'
            for args in (['init', '-q', str(repo)], ['-C', str(repo), '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                         '-c', 'core.hooksPath=/dev/null', 'commit', '-q', '--allow-empty', '-m', 'x']):
                subprocess.run(['git', *args], check=True)
            export(repo, 'HEAD', target)
            self.assertEqual(list(target.iterdir()), [])

    def test_the_published_list_is_complete(self):
        data = json.loads((ROOT / 'bench/manifests/real-bugs.json').read_text())
        self.assertEqual(len(data['tasks']), 10)
        for task in data['tasks']:
            self.assertTrue(task['fixed'] and task['tests'] and len(task['sources']) >= 2)
            self.assertEqual(len(task['prompt_sha256']), 64)
            self.assertNotIn('prompt', task)


if __name__ == '__main__':
    unittest.main()

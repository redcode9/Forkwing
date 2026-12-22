import json
import sys
import tempfile
import unittest
from pathlib import Path

from bench.hosted_check import LARGE, LIMITS, SUITES, command, failures, load, parse, rescore, sources


def text(*items):
    return 'noise\n' + '\n'.join(json.dumps(i) for i in items)


class HostedCheckTests(unittest.TestCase):
    def test_every_claude_run_has_a_spending_limit(self):
        found = command('claude', 'x', LIMITS['large'])
        self.assertEqual(found[found.index('--max-budget-usd') + 1], str(LIMITS['large']['usd']))
        self.assertNotIn('bypassPermissions', found)
        self.assertNotIn('--plugin-dir', found)
        self.assertIn('--plugin-dir', command('claude', 'x', LIMITS['large'], plugin='p'))
        self.assertIn('workspace-write', command('codex', 'x', LIMITS['small']))

    def test_claude_usage_includes_every_model(self):
        use = dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Skill', input=dict(skill='forkwing'))]))
        end = dict(type='result', total_cost_usd=.2, modelUsage=dict(a=dict(inputTokens=1, cacheReadInputTokens=5),
                                                                     b=dict(outputTokens=2)))
        found = parse('claude', text(use, end))
        self.assertEqual((found['loaded'], found['tokens'], found['usd'], found['models']), (True, 8, .2, ['a', 'b']))
        self.assertEqual(found['used'], ['forkwing'])

    def test_codex_loads_the_skill_by_reading_it(self):
        def ran(line):
            return dict(type='item.completed', item=dict(type='command_execution', command=line))
        self.assertTrue(parse('codex', text(ran('cat .agents/skills/forkwing/SKILL.md')))['loaded'])
        self.assertTrue(parse('codex', text(ran('cd .agents/skills/forkwing; cat references/planning.md')))['loaded'])
        self.assertFalse(parse('codex', text(ran('ls .agents')))['loaded'])

    @unittest.skipUnless(sys.platform == 'darwin', 'the check sandbox needs macOS')
    def test_large_tasks_start_broken_and_can_be_solved(self):
        for task in SUITES['large'] + SUITES['hard']:
            _, base, dirty, checks = load(task)
            base = {**base, **dirty}
            self.assertGreaterEqual(len(checks), 8)
            solved = {**base, **sources(LARGE / task / 'reference')}
            self.assertEqual(failures(solved, checks), [], task)
            self.assertGreaterEqual(len(failures(base, checks)), 5, task)
            # A new module is a valid way to solve a task.
            self.assertEqual(failures(dict(solved, **{'extra/new.py': 'x = 1'}), checks), [])

    @unittest.skipUnless(sys.platform == 'darwin', 'the check sandbox needs macOS')
    def test_saved_runs_can_be_checked_again(self):
        _, base, _, checks = load('slug')
        row = dict(task='slug', host='codex', mode='without', rep=0, exit=0, success=True, failed=[], checks=9)
        with tempfile.TemporaryDirectory() as name:
            (Path(name) / 'runs.jsonl').write_text(json.dumps(row))
            (Path(name) / 'slug-codex-without-0.json').write_text(json.dumps(dict(files=base)))
            found, = rescore(Path(name))
            self.assertEqual((found['success'], found['failed'], found['checks']), (False, ['check'], 1))
            self.assertEqual(json.loads((Path(name) / 'runs.jsonl').read_text()), row)

    def test_missing_usage_stays_unknown(self):
        for host in ('claude', 'codex'):
            self.assertIsNone(parse(host, '')['tokens'])
        self.assertIsNone(parse('codex', text(dict(type='turn.completed')))['usd'])


if __name__ == '__main__':
    unittest.main()

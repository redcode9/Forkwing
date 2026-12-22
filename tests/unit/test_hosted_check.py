import json
import unittest

from bench.hosted_check import LIMITS, command, parse


def text(*items):
    return 'noise\n' + '\n'.join(json.dumps(i) for i in items)


class HostedCheckTests(unittest.TestCase):
    def test_every_claude_run_has_a_spending_limit(self):
        found = command('claude', 'x')
        self.assertEqual(found[found.index('--max-budget-usd') + 1], str(LIMITS['usd']))
        self.assertNotIn('bypassPermissions', found)
        self.assertIn('workspace-write', command('codex', 'x'))

    def test_claude_usage_includes_every_model(self):
        use = dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Skill', input=dict(skill='forkwing'))]))
        end = dict(type='result', total_cost_usd=.2, modelUsage=dict(a=dict(inputTokens=1, cacheReadInputTokens=5),
                                                                     b=dict(outputTokens=2)))
        found = parse('claude', text(use, end))
        self.assertEqual((found['loaded'], found['tokens'], found['usd'], found['models']), (True, 8, .2, ['a', 'b']))

    def test_codex_loads_the_skill_by_reading_it(self):
        def ran(line):
            return dict(type='item.completed', item=dict(type='command_execution', command=line))
        self.assertTrue(parse('codex', text(ran('cat .agents/skills/forkwing/SKILL.md')))['loaded'])
        self.assertFalse(parse('codex', text(ran('ls .agents')))['loaded'])

    def test_missing_usage_stays_unknown(self):
        for host in ('claude', 'codex'):
            self.assertIsNone(parse(host, '')['tokens'])
        self.assertIsNone(parse('codex', text(dict(type='turn.completed')))['usd'])


if __name__ == '__main__':
    unittest.main()

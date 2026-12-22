import json
import unittest

from bench.activation_study import TASKS, VARIANTS, customize, describe, loaded, summary
from bench.runner import evaluate, fixture
from bench.workflows import ROOT


def ask(name, arguments):
    call = dict(choices=[dict(delta=dict(tool_calls=[dict(index=0, function=dict(name=name, arguments=arguments))]))])
    return dict(body=('data: ' + json.dumps(call) + '\n').encode())


class ActivationStudyTests(unittest.TestCase):
    def test_only_a_request_for_this_skill_counts(self):
        self.assertTrue(loaded([ask('skill', '{"name": "forkwing"}')]))
        self.assertFalse(loaded([ask('skill', '{"name": "customize-opencode"}')]))
        self.assertFalse(loaded([ask('read', '{"filePath": "forkwing"}'), {}]))

    def test_only_the_description_changes(self):
        text = (ROOT / 'skills/forkwing/SKILL.md').read_text()
        changed = describe(text, 'New')
        self.assertEqual([a for a, b in zip(text.split('\n'), changed.split('\n')) if a != b],
                         [line for line in text.split('\n') if line.startswith('description: ')])
        self.assertTrue(all(callable(customize(v)) for v in VARIANTS))

    def test_every_task_starts_broken_and_is_new(self):
        pilot = {fixture(t)[0]['prompt'] for t in ('minimal', 'local', 'independent', 'contract', 'conflict',
                                                   'multi', 'risk', 'recovery')}
        for name, task in TASKS.items():
            self.assertNotIn(task['prompt'], pilot)
            if name != 'retry':  # the starting code never returns
                try:
                    self.assertEqual(evaluate(task['base'], {}, task['check']), 'failed', name)
                except RuntimeError:
                    pass  # the starting code raises, which also fails the check

    def test_missing_tokens_stay_unknown(self):
        row = dict(variant='note', loaded=True, success=False, tokens=None, seconds=1)
        self.assertIsNone(summary([row])['note']['mean_tokens'])
        self.assertEqual(summary([row])['note']['loaded'], 1)


if __name__ == '__main__':
    unittest.main()

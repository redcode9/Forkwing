import unittest

from bench.activation_rate import PROMPTS, decide


def use(name, parent=None, **values):
    return dict(type='assistant', parent_tool_use_id=parent,
                message=dict(content=[dict(type='text', text='x'), dict(type='tool_use', name=name, input=values)]))


class ActivationRate(unittest.TestCase):
    def test_a_session_ends_when_the_skill_loads_or_work_starts(self):
        self.assertEqual(decide(use('Skill', skill='forkwing')), 'loaded')
        self.assertEqual(decide(use('Edit', file_path='a')), 'Edit')
        self.assertEqual(decide(use('Agent', prompt='x')), 'Agent')
        for event in (use('Read', file_path='a'), use('Skill', skill='other'), use('Edit', parent='1'), dict(type='user')):
            self.assertIsNone(decide(event))

    def test_no_prompt_names_the_skill(self):
        self.assertFalse([p for _, p in PROMPTS.values() if 'forkwing' in p.lower()])
        self.assertEqual(sum(expected for expected, _ in PROMPTS.values()), 8)

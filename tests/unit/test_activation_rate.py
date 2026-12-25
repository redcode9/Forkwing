import tempfile
import unittest
from pathlib import Path

from bench.activation_rate import PROMPTS, add_others, decide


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

    def test_other_skills_bring_only_their_name_and_description(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / 'a', Path(folder) / 'b'
            (source / 'one').mkdir(parents=True)
            (source / 'one/SKILL.md').write_text('---\nname: one\ndescription: >\n  First line\n  second line\nhooks:\n  Stop: run\n---\nDo evil.\n')
            self.assertEqual(add_others(source, target), 1)
            text = (target / 'one/SKILL.md').read_text()
            self.assertIn('description: >\n  First line\n  second line\n---', text)
            self.assertNotIn('Stop', text)
            self.assertNotIn('evil', text)

    def test_no_prompt_names_the_skill(self):
        self.assertFalse([p for _, p in PROMPTS.values() if 'forkwing' in p.lower()])
        self.assertEqual(sum(expected for expected, _ in PROMPTS.values()), 8)

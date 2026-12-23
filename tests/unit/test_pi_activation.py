import json
import unittest

from bench.pi_activation import BODY, LISTED, answer, observe
from bench.workflows import ROOT


class PiActivationTests(unittest.TestCase):
    def test_markers_come_from_the_shipped_skill(self):
        text = (ROOT / 'skills/forkwing/SKILL.md').read_text()
        head, body = text.split('---', 2)[1:]
        self.assertIn(LISTED, head)
        self.assertNotIn(BODY, head)
        self.assertIn(BODY, body)

    def test_a_description_is_not_a_loaded_skill(self):
        self.assertEqual(observe([dict(text=LISTED)]), dict(requests=1, listed=True, loaded_at_start=False, loaded=False))
        self.assertTrue(observe([dict(text=LISTED), dict(text=BODY)])['loaded'])

    def test_the_scripted_model_asks_for_one_file(self):
        first = json.loads(answer(('read', dict(path='/p/SKILL.md'))).decode().split('\n')[0].removeprefix('data: '))
        call = first['choices'][0]['delta']['tool_calls'][0]['function']
        self.assertEqual((call['name'], json.loads(call['arguments'])), ('read', dict(path='/p/SKILL.md')))
        self.assertNotIn(b'tool_calls', answer(None))

    def test_guides_never_pipe_into_an_interpreter(self):
        # Hermes hides a skill that does, even in a project that the user trusts.
        for guide in (ROOT / 'skills/forkwing').rglob('*.md'):
            self.assertNotRegex(guide.read_text(), r'echo [^\n]*\| *(python|bash|sh)\b', guide.name)


if __name__ == '__main__':
    unittest.main()

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bench import arms, showcase


# Results of two versions can only be compared if the scenario is the same. Add new ones, never change these: docs/scenarios.md
FIXED = {
    'game': 'f9306b7ccf1d2dec',
    'shop': '333b47062039f2ae',
    'cleaner': '0b8603b4cc462522',
    'restaurant': '92d66315eede9558',
    'money': '72daba3007767201',
    'seating-plan': 'a52eb176e23b07db',
    'workout-timer': 'a1d5244aa535e33c',
    'recipe-box': 'ab773621460f5a5b',
    'quiz-night': 'edb77ef5d8a0a0e8',
    'photo-show': 'f9867b476e4dc762',
    'kids-painting': 'c4bbdb27d7808467',
    'tester': '8375ec8ad4eeaef9',
}


class Showcase(unittest.TestCase):
    def test_the_plan_names_known_ways(self):
        for case in showcase.PLAN['cases'].values():
            self.assertEqual({m for m in case['order'] if m not in arms.ARMS}, {'without', 'named'})
            self.assertEqual((len(case['order']), len(case['checks'])), (4, 16))

    def test_the_test_of_look_compares_two_versions(self):
        cases = showcase.PLANS['look']['cases']
        self.assertEqual(len(cases), 6)
        self.assertFalse(set(cases) & set(showcase.PLAN['cases']))
        for case in cases.values():
            self.assertEqual((case['order'], len(case['checks'])), (['before', 'named'], 12))

    def test_no_scenario_was_changed(self):
        now = {name: json.dumps([plan['model'], plan['limits'], case], sort_keys=True) for plan in showcase.PLANS.values() for name, case in plan['cases'].items()}
        now['tester'] = (showcase.ROOT / 'bench/manifests/tester.md').read_text()
        self.assertEqual({name: hashlib.sha256(text.encode()).hexdigest()[:16] for name, text in now.items()}, FIXED)

    def test_a_step_keeps_the_result_and_not_the_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            work, target = Path(folder, 'work'), Path(folder, 'step')
            for name in ('index.html', 'js/game.js', '.claude/skills/x.md', '.look/look.png', '.git/HEAD'):
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_text(name)
            showcase.keep(work, target)
            self.assertEqual(set(showcase.state(target)), {'index.html', 'js/game.js'})
            before = showcase.state(work)
            (work / 'index.html').write_text('new text')
            self.assertNotEqual(showcase.state(work), before)


if __name__ == '__main__':
    unittest.main()

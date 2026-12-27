from pathlib import Path
import tempfile
import unittest

from bench import arms, showcase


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

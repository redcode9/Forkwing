import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bench import arms, showcase


# Results of two versions can only be compared if the scenario is the same. Add new ones, never change these: docs/tests/scenarios.md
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
    'office-booking': '3ba5892ac3cfc881',
    'file-tidy': '7833599d3bd277c3',
    'hours-report': 'f62739ce9ac6b6bb',
    'tool-library-api': '131ded4e0ecc8d78',
    'medicine-diary': 'd829185ba8dae0cd',
    'change-watcher': 'f69b639f3e89a3d1',
    'trip-costs': '48c8c6a32b45ed31',
    'vocabulary-cards': '800856d3b48340b0',
    'cv-maker': '786cf89d79097e80',
    'safe-backup': 'c822b8062d4288ba',
    'todo-upgrade': 'a31080a34fc64771',
    'birthday-upgrade': '90c8a5ec51f58738',
    'sudoku': 'dca52110c18edd06',
    'address-labels': '8bdc880bed7b8cf0',
    'photo-shrinker': '93f652f88b205f88',
    'chart-maker': '79c434362c86312e',
    'date-finder': '5e2b7983b014f918',
    'contacts-cleaner': '36d7c9175f0d3c5c',
    'solitaire': 'f5d1f7f1417101b7',
    'table-tennis': '8dfebd06d2244fcd',
    'loan-planner': '71b5a0107a64ee7b',
    'habit-tracker': '2865e74e3b14c4fa',
    'room-planner': 'ad28400d4d071153',
    'find-in-papers': 'e2beb6938562c292',
    'draughts': 'fe312f50475406d7',
    'chore-rota': 'c34aa86bd8a99c59',
    'blood-pressure': 'ee6822dcbfaba868',
    'family-tree': 'c08eef8e92f8baa1',
    'music-player': '69fa7bf50c347ee2',
    'freezer-list': '39f6c95d5f3354e5',
    'cafe-orders': '1c35235d58af19f5',
    'gradebook': 'ca73a1deaa2a5076',
    'worksheets': 'a3a44b45c55577fc',
    'time-tracker': 'b4de5de31138bee6',
    'shift-rota': '8a6cd4b5933a4c1c',
    'class-letters': 'bcf1435f4679f6ec',
    'secret-santa': '80493bb0950754b2',
    'photo-jigsaw': '132a7c37a217171a',
    'typing-tutor': 'c9fd5ff883e61f2c',
    'pocket-money': '353328959f68dfb0',
    'word-search': '75708dc96885096f',
    'book-shelf': 'e147138edf355e07',
    'member-fees': '17c76edfa2e5734a',
    'repair-jobs': '49ba58b1d2d0106f',
    'due-dates': '25b7904fa4cf137f',
    'lesson-cards': 'd1a236afe49340ff',
    'project-timeline': '9336678a50841f8a',
    'club-vote': 'e253296693ec5f3a',
    'meter-readings': 'e5c2425a16008a97',
    'vegetable-garden': '44cc57555b6f6c6d',
    'knitting-pattern': '066b0b8c94200604',
    'football-lifts': 'ace532c8796ea8d9',
    'camping-packing': 'daecdf0a03d3bded',
    'theatre-rehearsals': 'd7a96ec74a960566',
    'cut-list': '2ff7c49edbeeb42d',
    'drink-chart': '5d2d23bfd7c71daa',
    'parents-evening': 'd9f2169858ce23c5',
    'stall-till': 'b8f80f1ef1931f7c',
    'leave-calendar': '4b0ee289be950298',
    'sell-for-others': '6a8c771f6f854c1e',
    'nest-boxes': '1f8e0a57869dc6ed',
    'meal-help': '834daa3f5898c021',
    'dance-formations': '1f19639d1a68ec6c',
    'grandmas-things': '92aed6bd6bcbc444',
    'bee-hives': '301c00933e03f9e0',
    'same-day-diary': '583957a56fa8f3a8',
    'guest-rooms': '326a70ce489313ab',
    'allergen-cards': 'c219c5d5996ccce4',
    'damage-reports': '2e25ea74c82cff0e',
    'wound-diary': '1cec9da60c724575',
    'exercise-sheets': '971af8d6a674fc29',
    'cover-lessons': 'd0acb408e28b05dc',
    'tester': '8375ec8ad4eeaef9',
}


class Showcase(unittest.TestCase):
    def test_the_plan_names_known_ways(self):
        for case in showcase.PLAN['cases'].values():
            self.assertEqual({m for m in case['order'] if m not in arms.ARMS}, {'without', 'named'})
            self.assertEqual((len(case['order']), len(case['checks'])), (4, 16))

    def test_the_test_of_look_compares_two_versions(self):
        for plan in ('look', 'programs', 'everyday'):
            cases = showcase.PLANS[plan]['cases']
            self.assertEqual(len(cases), 6)
            for case in cases.values():
                self.assertEqual((case['order'], len(case['checks'])), (['before', 'named'], 12))
        for plan in ('practical', 'daily', 'home', 'work', 'leisure', 'office', 'family', 'trade', 'clubs', 'services'):
            cases = showcase.PLANS[plan]['cases']
            self.assertEqual(len(cases), 6)
            for case in cases.values():
                self.assertEqual((case['order'], len(case['checks'])), (['before', 'named', 'without'], 14))
        names = [name for plan in showcase.PLANS.values() for name in plan['cases']]
        self.assertEqual(len(names), len(set(names)))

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
            (work / 'locked.txt').write_text('an agent tries a file that may not be read')
            (work / 'locked.txt').chmod(0)
            showcase.keep(work, target)
            self.assertNotIn('locked.txt', showcase.state(target))


if __name__ == '__main__':
    unittest.main()

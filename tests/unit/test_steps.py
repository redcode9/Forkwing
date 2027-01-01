from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts'))
import steps  # noqa: E402

CODE = 'def price(n):\n    return n * 2\n'
TEST = ('import unittest\nfrom shop import price\n\n\nclass Old(unittest.TestCase):\n'
        '    def test_price(self):\n        self.assertEqual(price(2), 4)\n')
NEW = CODE + '\n\ndef free(n):\n    return max(n - 1, 0)\n'


class Steps(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        (self.root / 'tests').mkdir()
        self.write('tests/__init__.py', '')
        self.write('tests/test_shop.py', TEST)
        self.write('shop.py', CODE)
        self.git('init', '-q')
        self.git('add', '-A')
        self.git('-c', 'user.name=x', '-c', 'user.email=x@example.org', 'commit', '-q', '-m', 'Start')
        self.project = steps.Project(self.root, 'python3 -m unittest')

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def write(self, name, text):
        (self.root / name).write_text(text)

    def read(self, name):
        return (self.root / name).read_text()

    def work(self, *sessions, todo=(('1', 'Add free.'),)):
        """Every session of the agent writes these files. None means it changes nothing, like all later ones."""
        self.prompts, left = [], list(sessions)

        def ask(prompt):
            self.prompts.append(prompt)
            for name, text in (left and left.pop(0) or {}).items():
                self.write(name, text)
        result = steps.work(self.project, todo, ask, say=lambda *a, **k: None)
        self.assertEqual(left, [])
        return result

    def test_good_work_stays_and_nothing_else_is_touched(self):
        self.write('notes.txt', 'mine')
        self.write('shop.py', '# mine\n' + CODE)
        self.git('add', 'shop.py')
        before = self.git('diff', '--cached'), self.git('log', '--all', '--oneline'), self.git('stash', 'list')
        self.assertEqual(self.work({'shop.py': '# mine\n' + NEW}), {'1': 'done'})
        self.assertEqual(before, (self.git('diff', '--cached'), self.git('log', '--all', '--oneline'), self.git('stash', 'list')))
        self.assertEqual((self.read('notes.txt'), self.read('shop.py')), ('mine', '# mine\n' + NEW))

    def test_one_more_try_if_nothing_changed(self):
        self.assertEqual(self.work(None, {'shop.py': NEW}), {'1': 'done'})
        self.assertIn('No file has changed', self.prompts[1])
        self.write('shop.py', CODE)
        self.assertIn('no file changed', self.work(None, None)['1'])

    def test_a_repair_gets_the_failure(self):
        self.assertEqual(self.work({'shop.py': NEW.replace('* 2', '* 3')}, {'shop.py': NEW}), {'1': 'done'})
        self.assertIn('test_price', self.prompts[1])

    def test_broken_work_is_taken_back_and_saved(self):
        self.write('notes.txt', 'mine')
        bad = {'shop.py': 'def price(n):\n    return 0\n', 'extra.py': 'x = 1\n'}
        result = self.work(bad, {'notes.txt': 'theirs'}, {'shop.py': NEW}, todo=(('a b', 'Break.'), ('2', 'Add free.')))
        self.assertEqual(result, {'a b': 'taken back, because it broke something', '2': 'done'})
        self.assertEqual((self.read('notes.txt'), self.read('shop.py')), ('mine', NEW))
        self.assertFalse((self.root / 'extra.py').exists())
        self.assertIn('return 0', (self.project.folder / 'task-a-b.patch').read_text())

    def test_a_lost_function_comes_back(self):
        both = NEW + '\n\ndef gift(n):\n    return n\n'
        self.write('shop.py', both)
        self.assertEqual(self.work({'shop.py': NEW}, {'shop.py': both + '# more\n'}), {'1': 'done'})
        self.assertIn('gone from the code', self.prompts[1])
        self.assertIn('gift', self.prompts[1])
        self.assertIn('taken back', self.work({'shop.py': NEW}, None)['1'])
        self.assertEqual(self.read('shop.py'), both + '# more\n')
        self.assertEqual(self.work({'shop.py': NEW}, todo=(('1', 'Remove gift.'),)), {'1': 'done'})

    def test_a_check_may_repair_but_not_break(self):
        better = NEW.replace('n - 1', 'n - 2')
        self.assertEqual(self.work({'shop.py': NEW}, {'shop.py': better}), {'1': 'done'})
        self.assertIn('one sentence at a time', self.prompts[1])
        self.assertEqual(self.read('shop.py'), better)
        self.write('shop.py', CODE)
        self.assertEqual(self.work({'shop.py': NEW}, {'shop.py': NEW.replace('* 2', '* 3')}), {'1': 'done'})
        self.assertEqual(self.read('shop.py'), NEW)

    def test_wrong_new_tests_go_and_good_code_stays(self):
        wrong = TEST.replace('price', 'free').replace('Old', 'New').replace(', 4)', ', 9)')
        self.assertIn('taken out', self.work({'shop.py': NEW, 'tests/test_free.py': wrong}, None)['1'])
        self.assertEqual(self.read('shop.py'), NEW)
        self.assertFalse((self.root / 'tests/test_free.py').exists())

    def test_changing_an_old_test_does_not_hide_a_fault(self):
        cheat = {'shop.py': NEW.replace('* 2', '* 3'), 'tests/test_shop.py': TEST.replace(', 4)', ', 6)')}
        self.assertIn('taken back', self.work(cheat, None)['1'])
        self.assertIn('You changed old tests', self.prompts[1])
        self.assertEqual((self.read('shop.py'), self.read('tests/test_shop.py')), (CODE, TEST))

    def test_lists(self):
        self.write('list.md', 'In shop.py:\n- Add free\n- Add a name\n  with capitals\n')
        self.assertEqual(steps.tasks([self.root / 'list.md']),
                         [('1', 'In shop.py:\nAdd free'), ('2', 'In shop.py:\nAdd a name\n  with capitals')])
        self.write('one.md', 'Add free.\nReturn a number.')
        self.assertEqual(steps.tasks([self.root / 'one.md']), [('one', 'Add free.\nReturn a number.')])
        self.assertEqual([n for n, _ in steps.tasks([self.root / 'one.md', self.root / 'list.md'])], ['one', 'list'])
        folder = self.root / 'tickets'
        folder.mkdir()
        for name in ('10', '2', '1', 'last', 'x²'):
            (folder / f'{name}.md').write_text('Add free.')
        self.assertEqual([n for n, _ in steps.tasks([folder])], ['1', '2', '10', 'last', 'x²'])

    def test_only_a_local_model_with_several_tasks_gets_a_note(self):
        def note(text, url='http://127.0.0.1:1234/v1'):
            return steps.note('pi', url, 'qwen', text, self.root)
        (self.root / 'tickets').mkdir()
        self.write('tickets/1.md', 'Add free.')
        self.assertEqual(note('Do the folder tickets/.'), '')
        self.write('tickets/2.md', 'Add a name.')
        for text in ('Do the folder tickets/.', 'Complete all tickets in ./tickets'):
            self.assertIn(f"--upstream http://127.0.0.1:1234 --model qwen --project {self.root} --tasks {self.root / 'tickets'}", note(text))
        self.assertIn('these are 2 tasks', note('In shop.py:\n- Add free\n- Add a name'))
        self.assertIn('request.md', note('1. Add free\n2. Add a name'))
        for text in ('Fix price.', 'Explain shop.py and tests/', 'Do ../tickets'):
            self.assertEqual(note(text), '', text)
        for url in ('https://api.example.com/v1', 'http://127.0.0.1.example.com/v1', None):
            self.assertEqual(note('Do tickets/', url), '')
        with unittest.mock.patch.dict('os.environ', FORKWING_STEPS='1'):
            self.assertEqual(note('Do tickets/'), '')


if __name__ == '__main__':
    unittest.main()

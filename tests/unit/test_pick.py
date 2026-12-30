"""Which model starts, decided by what each one reached in this project."""
import contextlib
import io
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts'
sys.path.insert(0, str(SCRIPTS))
import check  # noqa: E402


class Pick(unittest.TestCase):
    def pick(self, results, *models):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            check.pick(list(models), results)
        return out.getvalue().split('Start with ')[1].split('.')[0]

    def test_a_small_model_starts_until_it_fails_here(self):
        for results, wanted in (({}, 'haiku'), ({'haiku': (9, 10)}, 'haiku'), ({'haiku': (0, 1)}, 'haiku'), ({'haiku': (1, 8)}, 'opus')):
            self.assertEqual(self.pick(results, 'haiku', 'opus'), wanted, results)
        three = ('haiku', 'sonnet', 'opus')
        self.assertEqual(self.pick({'haiku': (1, 8)}, *three), 'sonnet')
        self.assertEqual(self.pick({'haiku': (1, 8), 'sonnet': (1, 8)}, *three), 'opus')
        self.assertEqual(self.pick({}, 'opus'), 'opus')
        # Sonnet reads and repairs at its own price, not at the price of Opus.
        self.assertEqual(self.pick({}, 'haiku', 'claude-sonnet-5-6'), 'haiku')
        self.assertEqual(self.pick({'haiku': (0, 3)}, 'haiku', 'claude-sonnet-5-6'), 'claude-sonnet-5-6')

    def test_unknown_names_go_by_their_order(self):
        self.assertEqual(self.pick({}, 'tiny-local', 'big-local'), 'tiny-local')
        self.assertEqual(self.pick({'tiny-local': (0, 9)}, 'tiny-local', 'big-local'), 'big-local')
        for wrong in ([], ['a', 'a']):
            with self.assertRaises(SystemExit):
                check.pick(wrong, {})

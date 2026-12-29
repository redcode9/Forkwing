"""The table in docs/tests/model-choice.md says what check.py --pick does."""
import contextlib
import io
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'skills/forkwing/scripts'))
import check  # noqa: E402


class Page(unittest.TestCase):
    def test_the_table_is_computed(self):
        rows = re.findall(r'^\| (No result yet|\d+ of \d+) \| (\w+) \|$', (ROOT / 'docs/tests/model-choice.md').read_text(), re.M)
        self.assertEqual(len(rows), 7)
        for passed, expected in rows:
            counts = {} if passed.startswith('No') else {'haiku': tuple(map(int, passed.split(' of ')))}
            with self.subTest(passed), contextlib.redirect_stdout(io.StringIO()) as said:
                check.pick(['haiku', 'opus'], counts)
            self.assertIn(f'Start with {expected.lower()}.', said.getvalue())

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bench import maintainability as debt


class Changes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base, self.good, self.bad = (self.root / p for p in ('base', 'good', 'bad'))
        for folder in (self.base, self.good, self.bad):
            folder.mkdir()
            (folder / 'old.py').write_text('if False: pass\n')
        self.block = 'a = read()\nb = clean(a)\nc = price(b)\nd = tax(c)\nsave(d)\n'
        (self.good / 'app.py').write_text(self.block + 'db.execute("select ?", (value,))\n')
        (self.bad / 'app.py').write_text(self.block * 2 + 'if False:\n    db.execute(f"select {value}")\n')
        (self.good / 'test_app.py').write_text('assert total(1) == 2\n')
        (self.bad / 'test_app.py').write_text('assert True\n')

    def test_plants_and_control(self):
        for tree, expected in [(self.good, 0), (self.bad, 1)]:
            row = debt.score(debt.diff(self.base, tree), debt.diff(self.base, self.good))
            for key in ('duplicate', 'dead', 'risk', 'weak'):
                self.assertEqual(row[key], expected, key)
            self.assertEqual(row['tests'], 1)
            self.assertEqual(row['reference'], 6)
            self.assertIsNone(row['mutation'])

    def test_fault_detection(self):
        for tree, outcome in [(self.good, 'killed'), (self.bad, 'survived')]:
            results = []
            for total in (lambda x: x + 1, lambda x: x - 1):
                try:
                    exec((tree / 'test_app.py').read_text(), {'total': total})
                    results.append('pass')
                except AssertionError:
                    results.append('assertion')
            row = debt.score([], trials=[results, ['pass', 'timeout'], ['error', 'assertion']])
            self.assertEqual(row['mutation'], {outcome: 1, 'invalid': 2})

    def test_packets(self):
        out = io.StringIO()
        folder = self.root / 'packets'
        args = ['tool', '--blind', str(folder), str(self.base), str(self.bad), str(self.good)]
        with patch('sys.argv', args), patch('sys.stdout', out), patch.object(debt.random.SystemRandom, 'shuffle') as shuffle:
            debt.main()
            shuffle.assert_called_once()
        rows = list(map(json.loads, out.getvalue().splitlines()))
        self.assertEqual({r['way'] for r in rows}, {'bad', 'good'})
        for row in rows:
            text = (folder / row['packet']).read_text()
            self.assertNotIn(str(self.root), text)
            self.assertIn('app.py', text)
            self.assertEqual('assert True' in text, row['way'] == 'bad')

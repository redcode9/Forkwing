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

    def test_repeated_lines(self):
        lines = ['call()\n'] * 300
        (self.base / 'old.py').write_text(''.join(lines))
        lines[1] = 'other()\n'
        (self.good / 'old.py').write_text(''.join(lines))
        parts = [p for p in debt.diff(self.base, self.good) if p['path'] == 'old.py']
        row = debt.score(parts)
        self.assertEqual((row['lines'], row['duplicate']), (2, 0))

    def test_archived_program(self):
        tree = self.root / 'cleaner-alone' / 'final'
        tree.mkdir(parents=True)
        for name in ('clean.pl', 'Clean.pm', 'clean.t'):
            (tree / name).write_text('use strict;\n')
        (self.root / 'runs.jsonl').write_text('{"case":"cleaner","mode":"alone"}')
        row, = debt.replay(self.root, 'showcase', {}, self.root)
        self.assertEqual((row['lines'], row['tests']), (2, 1))
        parts = list(debt.diff(None, tree))
        self.assertEqual({p['path'] for p in parts}, {'clean.pl', 'Clean.pm', 'clean.t'})

    def test_manifest_and_quoted_ticket(self):
        task = dict(id='long', instance='x', base='b', project='org/lib', reference='r')
        manifest = [dict(id='short', instance='x', base='b'),
                    dict(id='wrong', instance='x', base='other')]
        tasks = debt.match_tasks([task], manifest)
        self.assertNotIn('wrong', tasks)
        (self.root / 'runs.jsonl').write_text('{"run":"one","tickets":{"short":true}}')
        header = r'diff --git "a/project-01/\303\251.py" "b/project-01/\303\251.py"'
        patch_text = header + '\n@@ -0,0 +1 @@\n+call()\n'
        (self.root / 'one.diff').write_text(patch_text)
        self.assertEqual(debt.sections(patch_text)[0]['path'], 'project-01/é.py')
        with patch.object(debt, 'reference', return_value=debt.sections(patch_text)) as ref:
            row, = debt.replay(self.root, 'final', tasks, self.root)
            ref.assert_called_once_with(self.root.parent / 'repos/lib', 'b', 'r')
        self.assertEqual((row['lines'], row['reference']), (1, 1))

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
        (self.good / 'clean.t').write_text('ok(clean());\n')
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
            self.assertEqual('ok(clean());' in text, row['way'] == 'good')
            self.assertEqual('assert True' in text, row['way'] == 'bad')

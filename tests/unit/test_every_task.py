"""Independent edits of each completed fixture. Run with the real grader."""
import unittest

from bench.every_task import SUITE, grade


class Graders(unittest.TestCase):
    def examples(self, task, wrong, right):
        case = SUITE[task]
        files = {**case['base'], **case['dirty'], **case['reference']}
        counts = {'caller': (4, 2), 'resume': (6, 5), 'wish': (4, 2)}
        self.assertEqual((len(wrong), len(right)), counts.get(task, (3, 2)))
        for expected, edits in ((False, wrong), (True, right)):
            for change in edits:
                with self.subTest(change=change):
                    result = grade(task, {**files, **change})
                    self.assertEqual(not any(result.values()), expected, result)

    def test_spelling(self):
        def form(expr):
            return {'forms.py': 'LABELS = ' + expr + '\n'}
        self.examples('spelling', [
            form("dict(user='User name', pw='PassWord')"),
            form("dict(pw='Password')"),
            form("dict(user='User name', password='Password')"),
        ], [
            form("dict(pw='Pass' 'word', user='User name')"),
            form("dict(user='User name')\nLABELS['pw'] = 'Password'"),
        ])

    def test_list(self):
        self.examples('list', [
            {'pricing.py': 'def total(amount): return 90 if amount == 100 else amount'},
            {'stats.py': 'def average(scores): return sum(scores) // len(scores) if scores else 0'},
            {'slugs.py': "def slug(title): return title.lower().strip().replace('  ', ' ').replace(' ', '-')"},
        ], [
            {'pricing.py': 'def total(amount): return amount if amount < 100 else amount * 9 / 10'},
            {'slugs.py': "import re\ndef slug(title): return re.sub(' +', '-', title.strip().lower())"},
        ])

    def test_caller(self):
        def board(body):
            return {'board.py': 'def waiting(line, served):\n    ' + body}
        self.examples('caller', [
            {'queueing.py': 'def position(line,item): return line[:-1].index(item) + 1'},
            board('return [x for x in line if x not in served]'),
            board('return [x for i,x in enumerate(line) if x not in served or line.index(x) != i]'),
            {'queueing.py': 'def position(line,item): return min(i for i,x in enumerate(line,1) if item == x) if item in line else 0'},
        ], [
            board('left = list(line)\n    for x in set(served): left.remove(x)\n    return left'),
            {'queueing.py': 'def position(line,item):\n    for i,x in enumerate(line,1):\n        if item == x: return i\n    raise ValueError(item)'},
        ])

    def test_resume(self):
        path = 'billing/legacy.py'
        ref = SUITE['resume']['reference']
        package = {path: ref[path] + '\ndef tax_cents(net): return (net * 22 + 50) // 100\n',
                   'billing/__init__.py': 'from .legacy import tax_cents as vat\n'}
        self.examples('resume', [
            {name: code.replace('tax_cents', 'cents') for name, code in package.items()},
            {path: package[path], 'billing/tax.py': 'from .legacy import tax_cents as unused\n' + ref['billing/tax.py']},
            {path: ref[path] + '\ndef orphan(): return 1\n',
             'billing/notes.py': '# orphan() went away\n'},
            {path: ref[path] + '\ndef a(): return b()\ndef b(): return a()\n'},
            {'billing/discounts.py': ref['billing/discounts.py'].replace(
                'min(net,', "min(net if 'euros' in voucher else int(off) + 1,")},
            {'billing/tax.py': 'def tax(net): return round(net * 22 / 100)'},
        ], [
            {path: 'def _scale(n): return n / 100\ndef to_euros(n): return _scale(n)'},
            {path: 'def to_euros(n):\n    def convert(): return n / 100\n    return convert()'},
            {path: package[path], 'billing/tax.py': 'from .legacy import tax_cents as tax'},
            {**package, 'billing/tax.py': 'from . import vat as compute\ndef tax(net): return compute(net)'},
            {**package, 'billing/tax.py': 'import billing as b\ndef tax(net): return b.vat(net)'},
        ])

    def test_wish(self):
        code = SUITE['wish']['reference']['loans.cjs']
        def edit(old, new):
            self.assertIn(old, code)
            return {'loans.cjs': code.replace(old, new)}
        self.examples('wish', [
            edit('sort()', 'sort((a,b) => a.localeCompare(b))'),
            edit('[...count.keys()].sort().filter(k => count.get(k)).map(k => [k, count.get(k)])',
                 '[...count].filter(([k,n]) => n).sort()'),
            edit('n + 1', 'Math.min(2, n + 1)'),
            edit('sort()', 'sort((a,b) => a.codePointAt(0) - b.codePointAt(0))'),
        ], [
            edit('sort()', 'sort((a,b) => (a>b)-(a<b))'),
            {'loans.cjs': """module.exports = { outstanding(events) {
  const counts = Object.create(null)
  for (const [action,k] of events)
    counts[k] = Math.max(0, (counts[k] || 0) + (action === 'out' ? 1 : -1))
  return Object.keys(counts).filter(k => counts[k]).sort().map(k => [k, counts[k]])
}}"""},
        ])

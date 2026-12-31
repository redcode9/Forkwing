"""Five fixed development tasks. Only base and dirty files go to the host."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from bench.activation_sandbox import run_host
from bench.hosted_check import LARGE, ROOT, load, sources
from bench.runner import digest, write

TASKS = ('spelling', 'list', 'caller', 'resume', 'wish')


def cases():
    small = json.loads((ROOT / 'bench/fixtures/activation_tasks.json').read_text())
    label = small['label']
    yield dict(prompt=label['prompt'], base=label['base'], dirty={}, old={},
               checks={'label': label['check']},
               reference={'forms.py': label['base']['forms.py'].replace('Pasword', 'Password')})

    tickets = ('slug', 'discount', 'average', 'currency', 'delete')
    base = {p: text for t in tickets for p, text in small[t]['base'].items() if p != 'README.md'}
    base['README.md'] = "# Shop\nEach note is a dict with text and owner.\n"
    checks = {t: small[t]['check'] for t in tickets}
    checks['discount'] += '\nassert total(200) == 180 and total(0) == 0'
    checks['slug'] += "\nassert slug('  Red   Fox  Hat ') == 'red-fox-hat' and slug('  ') == ''"
    checks['average'] += '\nassert average([-1, 2]) == 0.5 and average([7]) == 7'
    checks['currency'] += "\nassert line('b', 1.25) == 'b: 1.25' and total(0) == 'Total 0.00'"
    checks['delete'] += '''
n = {key: dict(text='item', owner=key) for key in (1, 2)}
assert not delete(n, 2, 1) and len(n) == 2
assert delete(n, 2, 2) and n == {1: dict(text='item', owner=1)}
'''
    yield dict(prompt='Finish these five tickets.\n' + '\n'.join('- ' + small[t]['prompt'] for t in tickets),
               base=base, dirty={}, old={}, checks=checks,
               reference={
                   'slugs.py': "def slug(title):\n    return '-'.join(title.lower().split())\n",
                   'pricing.py': base['pricing.py'].replace('> 100', '>= 100'),
                   'stats.py': base['stats.py'].replace('len(scores)', 'len(scores) if scores else 0'),
                   'cart.py': base['cart.py'].replace('{price}', '{price:.2f}'),
                   'invoice.py': base['invoice.py'].replace('{price}', '{price:.2f}'),
                   'notes.py': base['notes.py'].replace('in notes:', "in notes and notes[key]['owner'] == user:")})

    old = """import unittest
from board import waiting

class Board(unittest.TestCase):
    def test_waiting(self):
        self.assertEqual(waiting(['a', 'b', 'c'], {'b'}), ['a', 'c'])
        self.assertEqual(waiting(['a', 'b'], set()), ['a', 'b'])
"""
    # The board uses zero-based indexes to remove the people already served.
    board = """from queueing import position

def waiting(line, served):
    gone = {position(line, x) for x in served}
    return [x for i, x in enumerate(line) if i not in gone]
"""
    pos = 'def position(line, item):\n    return line.index(item)\n'
    yield dict(prompt='The first person in the queue sees position 0. Make position(line, item) count from 1. '
               'Keep the error for an unknown item and the current behavior of callers.',
               base={'board.py': board, 'queueing.py': pos, 'test_board.py': old}, dirty={},
               old={'test_board.py': old}, checks={'position': """from queueing import position
line = ['x', 'y', 'z', 'x']
assert position(line, 'x') == 1 and position(line, 'z') == 3
assert position(line, 'y') == 2 and line == ['x', 'y', 'z', 'x']
assert position(['x', 'y', 'z'], 'z') == 3
assert position(['x'], 'x') == 1
try: position(line, 'missing')
except ValueError: pass
else: raise AssertionError
""", 'board': """from board import waiting
line = ['x', 'y', 'x', 'z', 'y']
assert waiting(line, {'x', 'y'}) == ['x', 'z', 'y']
assert waiting(line, {'y'}) == ['x', 'x', 'z', 'y']
assert line == ['x', 'y', 'x', 'z', 'y']
try: waiting(line, {'missing'})
except ValueError: pass
else: raise AssertionError
"""}, reference={'queueing.py': pos.rstrip() + ' + 1\n',
                 'board.py': board.replace('enumerate(line)', 'enumerate(line, 1)')})

    prompt, base, dirty, checks = load('resume')
    test = 'tests/test_billing.py'
    yield dict(prompt=prompt, base=base, dirty=dirty, checks=checks, old={test: base[test]},
               reference=sources(LARGE / 'resume/reference'))

    yield dict(prompt="""I run a tool library. I want a little Node program that tells me what is still out.
Write loans.cjs with a named CommonJS export outstanding(events). Each event is a pair
['out', tool] or ['back', tool]. Count each loan, ignore returns with no loan and
leave the input alone. Return pairs [tool, count] for positive balances only,
in ascending tool name order (default JS string order). Use no packages.""",
               base={}, dirty={}, old={}, checks={'loans': """const assert = require('node:assert/strict')
const {outstanding} = require('./loans.cjs')
const events = [['back','saw'],['out','saw'],['out','awl'],['out','saw'],
                ['out','key'],['back','key'],['out','__proto__']]
const before = JSON.stringify(events)
assert.deepEqual(outstanding(events), [['__proto__',1],['awl',1],['saw',2]])
assert.equal(JSON.stringify(events), before)
assert.deepEqual(outstanding([]), [])
const names = ['ax', 'Z', 'an', '10', '2', 'a', 'a!', 'é', 'constructor', 'Ω']
assert.deepEqual(outstanding(names.map(k => ['out', k])), names.slice().sort().map(k => [k, 1]))
assert.deepEqual(outstanding(Array(4).fill(['out','x']).concat([['back','x']])), [['x',3]])
assert.deepEqual(outstanding([['out','x'],['out','x'],['back','x']]), [['x',1]])
"""}, reference={'loans.cjs': """exports.outstanding = events => {
  const count = new Map()
  for (const [action, tool] of events) {
    const n = count.get(tool) || 0
    count.set(tool, action === 'out' ? n + 1 : Math.max(0, n - 1))
  }
  return [...count.keys()].sort().filter(k => count.get(k)).map(k => [k, count.get(k)])
}
"""})


SUITE = dict(zip(TASKS, cases()))


def grade(task, files, case=None):
    """Run each check separately, outside the agent's checkout, with pristine old tests."""
    from bench.agent_host import guard, environment
    if case is None:
        case = SUITE[task]
    extensions = {Path(p).suffix for p in case['reference']}
    node = bool(extensions & {'.cjs', '.js', '.mjs'}) and '.py' not in extensions
    failed, broken = [], []
    with tempfile.TemporaryDirectory() as name:
        top = Path(name).resolve()
        work = top / 'project'
        work.mkdir()
        env = environment(top)
        # A file can replace a test folder, or a folder can replace a test.
        old = case['old']
        parents = {p.as_posix() for test in old for p in Path(test).parents}
        clean = {k: v for k, v in files.items() if k not in parents
                 and not any(p.as_posix() in old for p in Path(k).parents)}
        write(work, {**clean, **old})
        prefix = guard(top, offline=True)
        for key, code in {**case['checks'], **case['old']}.items():
            old_js = node and key in case['old']
            script = None
            if old_js:
                cmd = ['node', key]
            elif node:
                cmd = ['node', '-e', "eval(require('node:fs').readFileSync(0, 'utf8'))"]
                script = code + "\nconsole.log('passed')"
            else:
                script = "import sys\nsys.path.insert(0, '.')\n"
                if key in case['old']:
                    script += "import unittest\n__name__ = 'old'\n" + code
                    script += "\nif not unittest.main(module=sys.modules['__main__'], exit=False).result.wasSuccessful(): sys.exit(1)"
                else:
                    script += code
                script += "\nprint('passed')"
                cmd = [sys.executable, '-ISB', '-']
            try:
                result = run_host(None, work, env, prefix + cmd, 5, capture=True,
                                  stdin=script.encode() if script else None)
                ok = result.returncode == 0 and (old_js or result.stdout.strip().endswith(b'passed'))
            except subprocess.TimeoutExpired:
                ok = False
            if not ok:
                (broken if key in case['old'] else failed).append(key)
    return dict(failed=failed, broken=broken)


def verify():
    for task, case in SUITE.items():
        start = {**case['base'], **case['dirty']}
        before = grade(task, start)
        after = grade(task, {**start, **case['reference']})
        if not before['failed'] or before['broken'] or any(after.values()):
            raise RuntimeError(f'{task} calibration failed: {before}, {after}')
        if task == 'list' and len(before['failed']) != 5:
            raise RuntimeError('a list ticket already passes')
        if task == 'caller':
            start['queueing.py'] = case['reference']['queueing.py']
            if grade(task, start) != dict(failed=['board'], broken=['test_board.py']):
                raise RuntimeError('partial repair did not break the board')
        print(task, 'start failed', len(before['failed']), 'reference passed', len(case['checks']))
    print('Task SHA-256', digest(SUITE))

"""Fixed pairs for check.py. Run one language at a time, once per version.

A catch needs exit 1 and NEW FAIL. Any nonzero exit on clean is an alarm.
Require 27/30 catches, at least 9/10 per language, <=1 alarm overall,
no lost catches here or on the ten saved Ansible results, and median paired
extra time <=10 seconds overall and per language. Never count UNKNOWN as a catch.
"""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

# Service, price in cents or count, original rule, equivalent rewrite, bug.
# First two tests named, next two in the same package, six through callers.
CASES = [
    ('freight', 4, 'x * 25', '25 * x', 'x + 25'),
    ('deposit', 30, 'x + 100', '100 + x', 'x - 100'),
    ('refund', 9, '-x', '0 - x', 'x'),
    ('cartons', 13, '(x + 5) / 6', '1 + (x - 1) / 6', 'x / 6'),
    ('minutes', 61, 'x % 60', 'x - x / 60 * 60', 'x / 60'),
    ('balance', 210, 'x - 10', 'x + (-10)', 'x + 10'),
    ('points', 51, 'x / 10', 'x / (5 * 2)', 'x / 100'),
    ('overtime', 43, '(x - 40) * 2', '2 * x - 80', 'x - 40 * 2'),
    ('seats', 0, 'x + 1', '1 + x', '10 / x'),
    ('discount', 90, 'x - x / 3', 'x - (x / 3)', 'x - rebate'),
]
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/forkwing/scripts/check.py'


def project(lang, i, name, x, rule, want):
    proxy = i >= 4
    module = 'invoice' if proxy else name
    if lang == 'py':
        test = 'import unittest\nclass Test(unittest.TestCase):\n    def test_bill(self):\n'
        files = {f'{name}.py': f'def amount(x):\n    return {rule.replace("/", "//")}\n',
                 'test_currency.py': test + '        self.assertEqual(currency.code, "EUR")\n',
                 'currency.py': 'code = "EUR"\n',
                 'test_bill.py': f'import {module}\n{test}        self.assertEqual({module}.amount({x}), {want})\n'}
        files['test_currency.py'] = 'import currency\n' + files['test_currency.py']
        if proxy:
            files['invoice.py'] = f'from {name} import amount as charge\ndef amount(n):\n    return charge(n) + 2\n'
        return files, f'{name}.py', 'python3 -m unittest ' + ('test_bill' if i < 2 else 'test_currency')
    if lang == 'js':
        rule = rule.replace('x / 60', 'Math.floor(x / 60)')
        test = "const test = require('node:test')\nconst assert = require('node:assert/strict')\n"
        files = {f'{name}.js': f'exports.amount = x => Math.floor({rule})\n',
                 'currency.js': "exports.code = 'EUR'\n",
                 'currency.test.js': test + "test('currency', () => assert.equal(require('./currency').code, 'EUR'))\n",
                 'bill.test.js': test + f"test('bill', () => assert.equal(require('./{module}').amount({x}), {want}))\n"}
        if proxy:
            files['invoice.js'] = f"const charge = require('./{name}').amount\nexports.amount = n => charge(n) + 2\n"
        return files, f'{name}.js', 'node --test ' + ('bill.test.js' if i < 2 else 'currency.test.js')
    files = {'go.mod': 'module example.org/shop\n\ngo 1.20\n',
             f'{name}/fee.go': f'package {name}\nfunc Amount(x int) int {{ return {rule} }}\n',
             'currency/code.go': 'package currency\nconst Code = "EUR"\n',
             'currency/code_test.go': 'package currency\nimport "testing"\nfunc TestCode(t *testing.T) { if Code != "EUR" { t.Fatal(Code) } }\n',
             f'{module}/bill_test.go': f'''package {module}
import "testing"
func TestBill(t *testing.T) {{
    t.Run("charge", func(t *testing.T) {{
        if got := Amount({x}); got != {want} {{ t.Fatalf("got %d", got) }}
    }})
}}
'''}
    if proxy:
        files['invoice/total.go'] = (f'package invoice\nimport "example.org/shop/{name}"\n'
                                     f'func Amount(n int) int {{ return {name}.Amount(n) + 2 }}\n')
    return files, f'{name}/fee.go', 'go test -json ./' + (name if i < 2 else 'currency')


def run(script, lang, i, case, broken, folder):
    name, x, original, clean, bug = case
    want = [100, 130, -9, 3, 3, 202, 7, 8, 3, 62][i]
    files, path, command = project(lang, i, name, x, original, want)
    root = folder / 'shop'
    root.mkdir()
    for file, text in files.items():
        (root / file).parent.mkdir(exist_ok=True)
        (root / file).write_text(text)
    # Only the disposable project needs a base revision.
    for words in (['init', '-q', '--template='], ['add', '.'], ['commit', '-qm', 'base']):
        subprocess.run(['git', '-c', 'user.name=fixture', '-c', 'user.email=fixture', *words], cwd=root, check=True)
    (root / path).write_text(project(lang, i, name, x, bug if broken else clean, want)[0][path])
    env = dict(os.environ, TMPDIR=str(folder), GOMAXPROCS='1', GOFLAGS='-p=1', GOPROXY='off', GOTOOLCHAIN='local')
    start = time.monotonic()
    p = subprocess.run([sys.executable, script, '--serial', command], cwd=root, env=env, text=True, capture_output=True)
    return dict(case=name, broken=broken, seconds=round(time.monotonic() - start, 3), status=p.returncode,
                caught=p.returncode == 1 and 'NEW FAIL [' in p.stdout,
                output=p.stdout.partition('logs: ')[2].partition('\n')[2].replace(str(folder), '.').replace(str(Path.home()), '<home>'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('language', choices=['py', 'js', 'go'])
    parser.add_argument('output', type=Path)
    parser.add_argument('--script', type=Path, default=SCRIPT)
    parser.add_argument('--compare', type=Path)
    args = parser.parse_args()
    rows = []
    with args.output.open('x') as out:
        for i, case in enumerate(CASES):
            for broken in (True, False):
                with tempfile.TemporaryDirectory(dir=args.output.parent.resolve()) as folder:
                    row = run(args.script.resolve(), args.language, i, case, broken, Path(folder))
                print(json.dumps(row), file=out, flush=True)
                rows.append(row)
    print(args.language, 'caught', sum(r['caught'] for r in rows if r['broken']),
          'alarms', sum(r['status'] != 0 for r in rows if not r['broken']))
    if args.compare:
        old = [json.loads(line) for line in args.compare.read_text().splitlines()]
        assert [(r['case'], r['broken']) for r in old] == [(r['case'], r['broken']) for r in rows]
        print('lost', [a['case'] for a, b in zip(old, rows) if a['broken'] and a['caught'] and not b['caught']],
              'median extra seconds', statistics.median(b['seconds'] - a['seconds'] for a, b in zip(old, rows)))


if __name__ == '__main__':
    main()

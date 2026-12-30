import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts/check.py'
SPEC = importlib.util.spec_from_file_location('check', SCRIPT)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)
PYTHON = shlex.quote(sys.executable)
UNITTEST = f'{PYTHON} -m unittest'
CASE = 'import unittest\nclass T(unittest.TestCase):\n'
ADD = CASE + '    def test_old(self): self.fail()\n    def test_new(self): self.assertTrue({})\n'


class Check(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name).resolve()
        self.repo, self.tmp = base / 'my project', base / 'temporary files'
        self.repo.mkdir()
        self.tmp.mkdir()

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'core.hooksPath=/dev/null',
                        *args], cwd=self.repo, check=True, stdout=subprocess.DEVNULL)

    def commit(self, **files):
        self.git('init', '-q')
        for name, text in files.items():
            self.write(name.replace('__', '/') + '.py', text)
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', 'Start')

    def check(self, *args, cwd=None):
        env = dict(os.environ, TMPDIR=str(self.tmp))
        done = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.repo, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=60)
        return done.returncode, done.stdout

    def output(self, text, code=1):
        """A command that prints a saved runner report."""
        self.write('report.txt', text)
        self.write('report.sh', f'cat report.txt; exit {code}')
        return 'sh report.sh'

    def test_old_failure_stays_old_and_new_failure_is_named(self):
        self.commit(test_add=ADD.format('True'))
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 0, out)
        self.assertIn('OLD', out)
        self.write('test_add.py', ADD.format('False'))
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r'new: test_new')
        self.assertNotRegex(out, r'new: test_old')

    def test_whole_diagnostic(self):
        body = CASE + '    def test_a(self): self.fail({!r})\n'
        for prefix in ('', 'first line' + 'x' * 250 + '\n'):
            with self.subTest(multiline=bool(prefix)):
                self.commit(test_a=body.format(prefix + 'id=11'))
                self.write('test_a.py', body.format(prefix + 'id=12'))
                code, out = self.check(UNITTEST)
                self.assertEqual(code, 1, out)
                for part in ('UNKNOWN', 'id=11', 'id=12'):
                    self.assertIn(part, out)

    def test_continuation_after_runner_error(self):
        for report in ('____ adds ____\nE   assert old\n{}\n=== short test summary info ===\nFAILED t.py::adds - old\n1 failed in 0.1s',
                       'not ok 1 - adds\n  error: old\n    {}\n# tests 1\n# fail 1'):
            with self.subTest(report=report):
                command = self.output(report.format('first value'))
                self.commit()
                self.output(report.format('other value'))
                code, out = self.check(command)
                self.assertEqual(code, 1, out)
                self.assertIn('first value', out)
                self.assertIn('other value', out)

    def test_a_line_of_the_diagnostic_can_look_like_a_header(self):
        report = ('____ adds ____\nE   assert old\nERROR in response\n{}\n'
                  '=== short test summary info ===\nFAILED t.py::adds - old\n1 failed in 0.1s')
        command = self.output(report.format('first value'))
        self.commit()
        self.output(report.format('second value'))
        code, out = self.check(command)
        self.assertEqual(code, 1, out)
        self.assertIn('first value', out)
        self.assertIn('second value', out)

    def test_pytest_failure_identity(self):
        def result(line, message, captured='log'):
            report = (f'____ T.test_a ____\nself = <T at 0x{line}>\n>   call()\nE   {message}\n'
                      f'test_a.py:{line}: AssertionError\n--- Captured stdout call ---\nE   {captured}\n'
                      f'=== warnings summary ===\n{line} warnings\n=== short test summary info ===\n'
                      f'FAILED test_a.py::T::test_a - {message.splitlines()[0]}\n1 failed in 0.{line}s')
            return dict(CHECK.read(report, 'pytest', 1), status=1, links=[], missing=set())
        text = "AssertionError: expected 1\nE    + where 2 = <MagicMock id='137912345678910'>.call_count"
        base = result(12, text)
        for message, expected in (
                (text.replace('1379', '1390'), 'OLD FAIL'),
                (text.replace('AssertionError', 'TypeError'), 'UNKNOWN'),
                (text.replace('expected 1', 'expected 2'), 'UNKNOWN'),
                (text.replace('where 2', 'where 1'), 'UNKNOWN')):
            with self.subTest(message=message):
                self.assertEqual(CHECK.judge(result(43, message, 'other'), base, bool)[0], expected)
        for a, b in (("id='11'", "id='12'"), ('wrong 0xabc', 'wrong 0xdef')):
            self.assertEqual(CHECK.judge(result(1, a), result(1, b), bool)[0], 'UNKNOWN')
        chain = 'ValueError: caught\n\ntest_a.py:6: ValueError\n\n>   cleanup()\nE   '
        self.assertEqual(CHECK.judge(result(1, chain + 'TypeError: new'),
                                     result(1, chain + 'AssertionError: old'), bool)[0], 'UNKNOWN')
        self.assertEqual(CHECK.judge(result(1, "user id='1234567890123'>"),
                                     result(1, "user id='1234567890124'>"), bool)[0], 'UNKNOWN')
        timed = 'ValueError: /tmp/tmpabcdefgh/job.py:32: load took 0.21s'
        moved = 'ValueError: /tmp/tmp01234567/job.py:43: load took 0.09s'
        self.assertEqual(CHECK.judge(result(1, timed), result(1, moved), bool)[0], 'OLD FAIL')
        self.assertEqual(CHECK.judge(result(1, timed), result(1, moved.replace('job', 'cart')), bool)[0], 'UNKNOWN')

    def test_pytest_failure_site(self):
        def result(path='cart/stock.py', phase='', line=3, short=False, error_summary=False):
            title = f'ERROR at {phase} of test_bill' if phase else 'test_bill'
            error = "E   KeyError: 'sku'\n"
            body = (f'{path}:{line}: in bill\n' + error if short else
                    error + (f'{path}:{line}: KeyError\n' if path else ''))
            report = (f'____ {title} ____\n{body}=== short test summary info ===\n'
                      + ('ERROR' if phase or error_summary else 'FAILED') + ' test_bill.py::test_bill\n1 failed in 0.1s')
            return dict(CHECK.read(report, 'pytest', 1), status=1, links=[], missing=set())

        for short in (True, False):
            for phase in ('', 'setup', 'teardown'):
                with self.subTest(short=short, phase=phase):
                    base = result(phase=phase, short=short)
                    self.assertEqual(CHECK.judge(result(phase=phase, line=90, short=short), base, bool)[0], 'OLD FAIL')
                    self.assertEqual(CHECK.judge(result(phase='teardown' if phase != 'teardown' else 'setup', short=short),
                                                 base, bool)[0], 'UNKNOWN')
                    self.assertEqual(CHECK.judge(result('shop/stock.py', phase, short=short), base, bool)[0], 'UNKNOWN')
        for report in (result(''), result('/outside/stock.py'), result('../stock.py'), result(phase='unknown'),
                       result(error_summary=True)):
            with self.subTest(report=report):
                self.assertEqual(CHECK.judge(report, report, bool)[0], 'UNKNOWN')

    def test_pytest_last_frame(self):
        def result(frame):
            report = ('____ test_price ____\ntest_price.py:7: in test_price\n    price()\n'
                      + frame + '\n    raise ValueError\nE   ValueError: missing\n'
                      '=== short test summary info ===\nFAILED test_price.py::test_price\n1 failed in 0.1s')
            return dict(CHECK.read(report, 'pytest', 1), status=1, links=[], missing=set())

        for path in ('one.pyx', 'src/rates', 'a folder/price.c'):
            base = result(path + ':8: in price')
            self.assertEqual(CHECK.judge(result(path + ':10: in price'), base, bool)[0], 'OLD FAIL')
            self.assertEqual(CHECK.judge(result('two.pyx:8: in price'), base, bool)[0], 'UNKNOWN')
        for frame in ('<string>:1: in price', '???: in price', 'one.pyx:?: in price', '/lib/cart.pyx:3: in price'):
            with self.subTest(frame=frame):
                self.assertEqual(CHECK.judge(result(frame), result(frame), bool)[0], 'UNKNOWN')

    def test_run_values_in_failures(self):
        def result(message):
            report = ('____ test_version ____\nE   AssertionError: ' + message +
                      '\nt.py:5: AssertionError\n=== short test summary info ===\nFAILED t.py::test_version\n1 failed in 0.1s')
            return dict(CHECK.read(report, 'pytest', 1), status=1, links=[], missing=set())

        old = "<function match at 0x7f9ec699b240>('ansible 2.11.0.dev0 (detached HEAD e889b1063f) last updated 2026/12/30 16:37:31 (GMT +000)')"
        now = old.replace('7f9ec699b240', '78df4e773240').replace('16:37:31', '16:42:48')
        for a, b in (
                (old, now),
                ('2026-12-30T16:37:31.009Z', '2027-01-02T18:44:55+02:00'),
                ('2026-12-30', '2027-01-01'),
                ('2026/12/30', '2027/01/01'),
                ('16:37:31 GMT+0100', '17:00:02 GMT+0200'),
                ('2026/12/30 16:37:31 (GMT +000)', '2027/01/01 13:15:12 (GMT +010)'),
                ('12/30/2026 9:31 PM', '01/02/2027 7:32 AM'),
                ('Wed, 30 Dec 2026 16:37:31 GMT', 'Thu, 31 Dec 2026 09:02:15 GMT'),
                ('16:37:31 UTC', '17:00:02 GMT'),
                ('in 0.31s', 'in 0.42s'),
                ('PID 188 pid=34 process id: 20', 'PID 234 pid=95 process id: 42'),
                ('/tmp/tmp.abc81923/a', '/tmp/tmp.Xy334432/a'),
                ('<tmp>/tmpabcdefgh', '<tmp>/tmp12345678'),
                ('http://localhost:41392/a 127.0.0.1:8001 [::1]:90', 'http://localhost:5555/a 127.0.0.1:3122 [::1]:81')):
            with self.subTest(a=a):
                self.assertEqual(CHECK.judge(result(b), result(a), bool)[0], 'OLD FAIL')
        for a, b in (
                (old, now.replace('2.11', '2.12')), (old, now.replace('e889', 'e890')),
                ('3 != 4', '3 != 5'), ('price $3.14', 'price $3.15'), ('2026', '2027'),
                ('in 2026', 'in 2027'),
                ('id=10', 'id=11'), ('v2.11.0', 'v2.11.1'), ('api:8001', 'api:8002'),
                ('x.localhost:41', 'x.localhost:42'), ('127.0.0.1:80/1', '127.0.0.1:81/2'),
                ('file.js:15:23', 'file.js:16:23'), ('expected 1:32 scale', 'expected 1:48 scale'),
                ('cannot process 3 items', 'cannot process 4 items'),
                ('/tmp/tmpabcdefgh/a', '/tmp/tmpabcdefgh/b'), ('in 0.31 USD', 'in 0.32 USD')):
            with self.subTest(a=a):
                self.assertEqual(CHECK.judge(result(b), result(a), bool)[0], 'UNKNOWN')

    def test_pytest_titles_must_identify_the_failure(self):
        body = ('___ test_add ___\nE   assert old\ncart.py:3: AssertionError\n=== short test summary info ===\n'
                'FAILED a.py::test_add\nFAILED b.py::test_add\n2 failed in 0.1s')
        result = dict(CHECK.read(body, 'pytest', 1), status=1, links=[], missing=set())
        self.assertEqual(CHECK.judge(result, result, bool)[0], 'UNKNOWN')

    def pytest_script(self, script):
        self.write('bin/pytest', '#!/bin/sh\n' + script)
        (self.repo / 'bin/pytest').chmod(0o755)
        return 'bin/pytest'

    def test_split_test_needs_passing_replacements(self):
        cmd = self.pytest_script("""echo 'test_bill.py::test_keep PASSED'
echo 'test_bill.py::test_tax[1] PASSED'
if grep -q filtered test_bill.py; then echo '2 passed, 1 deselected in 0.1s'; exit; fi
echo 'test_bill.py::test_discount PASSED'
echo '3 passed in 0.1s'
""")
        keep = 'def test_keep(): pass\n'
        self.commit(test_bill=keep + 'def test_old(): pass\n')
        body = keep + 'def test_tax(): pass\ndef test_discount(): pass\n'
        self.write('test_bill.py', body)
        code, out = self.check(cmd + ' test_bill.py')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('CLEAN'), out)
        self.assertIn('removed or renamed tests, look at them: test_bill.py::test_old', out)
        self.write('test_bill.py', body + '# filtered\n')
        code, out = self.check(cmd + ' test_bill.py')
        self.assertEqual(code, 1, out)
        self.assertIn('old test names not checked: test_bill.py::test_old', out)

    def test_disappearing_tests(self):
        self.commit(test_total=CASE + '    def test_refund(self): pass\n')
        self.write('test_total.py', CASE + '    def test_charge(self): pass\n')
        code, out = self.check(UNITTEST)
        self.assertIn('test_refund', out)
        self.assertNotIn('NEW FAIL', out)
        self.assertIn('not checked', out)
        self.assertEqual(code, 1)

    def test_short_summary_is_not_the_diagnostic(self):
        text = '=== short test summary info ===\nFAILED t.py::adds - {}...\n1 failed in 0.1s'
        command = self.output(text.format('earlier'))
        self.commit()
        for value in ('earlier', 'later'):
            self.output(text.format(value))
            code, out = self.check(command)
            self.assertEqual(code, 1, out)
            for part in ('UNKNOWN', 'earlier...', value + '...'):
                self.assertIn(part, out)

    def test_names_and_data(self):
        self.write('rates.json', '{}')
        self.commit(fees='def issue_refund(): return 1\n', test_lookup='import api\napi.issue_refund()',
                    test_data='load("rates.json")', test_extra='import fees', test_far='api.issue_refunds()')
        self.write('fees.py', 'def issue_refund(): return 2\n')
        self.write('rates.json', '{"x":2}')
        selected = CHECK.affected(self.repo, str(self.repo), 'HEAD', [('M', 'fees.py'), ('M', 'rates.json')])
        self.assertEqual(set(selected), {'test_data.py', 'test_lookup.py', 'test_extra.py'})

    def test_untracked_data_reaches_the_same_caller_as_staged_data(self):
        self.commit(test_ping=CASE + '    def test_ping(self): pass\n',
                    test_tax=CASE + '    def test_rate(self):\n        from pathlib import Path\n'
                                    '        self.assertFalse(Path("rates.json").exists())\n')
        self.write('rates.json', '{}')
        for staged in (False, True):
            if staged:
                self.git('add', 'rates.json')
            with self.subTest(staged=staged):
                code, out = self.check(UNITTEST + ' test_ping')
                self.assertEqual(code, 1, out)
                self.assertIn('new: test_rate', out)

    def test_nearest_first(self):
        self.commit(fees='class Tax:\n    def refund(self): return 1\n',
                    test_z='from fees import Tax\nTax().refund()', test_a='from fees import Tax\nTax()')
        self.write('fees.py', 'class Tax:\n    def refund(self): return 2\n')
        self.assertEqual(CHECK.affected(self.repo, str(self.repo), 'HEAD', [('M', 'fees.py')])[0], 'test_z.py')

    def test_low_cost_before_dispatch(self):
        guide = (SCRIPT.parents[1] / 'SKILL.md').read_text().split('## Several tasks')[1].split('## Unclear')[0]
        self.assertLess(guide.index('low cost'), guide.index('start one agent'))
        self.assertNotIn('In the background', guide)
        self.assertIn('worker repairs', guide)
        self.assertIn('lead repairs', guide)

    def test_quick_look_shows_the_failure_and_runs_no_base(self):
        self.commit(test_add=ADD.format('True'))
        code, out = self.check('--task', '1', UNITTEST)
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL     [1]', out)
        self.assertIn('self.fail()', out)
        self.assertNotIn('Changed', out)
        self.assertEqual([p.name for p in self.tmp.rglob('*.log')], ['1-now.log'])
        self.write('test_add.py', CASE + '    def test_a(self): pass\n')
        code, out = self.check('--task', '1', UNITTEST)
        self.assertEqual(code, 0, out)
        self.assertIn('nothing fails', out)

    def test_all_checks_the_last_command_of_every_task_against_the_base(self):
        case = CASE + '    def test_a(self): self.assertTrue({})\n'
        self.commit(a__test_a=case.format('False'), b__test_b=case.format('True'))
        code, out = self.check('--all')
        self.assertEqual(code, 2, out)
        self.assertIn('no --task since the last commit', out)
        self.write('b/test_b.py', case.format('False'))
        self.check('--task', '01', 'false')
        self.check('--task', '01', f'cd "{self.repo}/a" && {UNITTEST}')
        self.check('--task', '02', '--env', 'MARK', 'x y', '--', 'test "$MARK" = "x y" && ' + UNITTEST, cwd=self.repo / 'b')
        code, out = self.check('--all', '--allow', 'b')
        self.assertEqual(code, 1, out)
        self.assertIn('OLD FAIL [01]', out)
        self.assertIn('NEW FAIL [02]', out)
        self.assertNotIn('Outside', out)
        # The next commit starts a new round.
        self.git('commit', '-q', '-am', 'Next')
        self.assertIn('no --task since the last commit', self.check('--all')[1])

    def test_commands_left_by_somebody_else_do_not_run(self):
        self.commit()
        self.check('--task', '1', 'true')
        folder = next(self.tmp.glob('fw-tasks-*'))
        folder.chmod(0o777)
        code, out = self.check('--all')
        self.assertEqual(code, 1, out)
        self.assertIn('not a private folder', out)

    def test_a_task_without_an_outcome_cannot_close_a_round(self):
        self.commit()
        self.check('--task', 'first', 'true')
        path = next(self.tmp.glob('fw-tasks-*/first.json'))
        batch = json.loads(path.read_text())
        del batch[0]['passed']
        path.write_text(json.dumps(batch))
        code, out = self.check('--all')
        self.assertNotEqual(code, 0, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)
        self.assertIn('first', out)
        self.assertTrue(path.exists())

    def broken_now(self):
        """A test that passes on the base and fails now."""
        case = CASE + '    def test_a(self): self.assertTrue({})\n'
        self.commit(a__test_a=case.format('True'))
        self.write('a/test_a.py', case.format('False'))

    def test_a_path_that_reaches_the_present_code_is_never_an_old_failure(self):
        self.broken_now()
        link = self.repo.parent / 'link'
        link.symlink_to(self.repo)
        for folder in (f'{link}/a', '~/a', '$HOME/a', str(self.repo / 'a').replace(' ', '\\ ')):
            with patch.dict(os.environ, HOME=str(self.repo)):
                code, out = self.check(f'cd {folder} && {UNITTEST}')
            self.assertEqual(code, 1, folder + out)
            self.assertNotIn('OLD FAIL', out)

    def test_the_same_test_with_another_reason_is_not_an_old_failure(self):
        case = CASE + '    def test_a(self):\n        import pathlib, m\n        pathlib.Path("data.txt").read_text()\n        self.assertTrue(m.ok)\n'
        self.commit(test_a=case, m='ok = True\n')
        self.write('.gitignore', 'data.txt\n')
        self.write('data.txt', '')
        self.write('m.py', 'ok = False\n')
        code, out = self.check(UNITTEST)
        self.assertEqual(code, 1, out)
        self.assertIn('another reason', out)

    def test_ignored_settings_are_on_the_base_too(self):
        case = CASE + '    def test_a(self):\n        import pathlib, m\n        self.assertTrue(pathlib.Path(".env").exists() and m.ok)\n'
        self.commit(test_a=case, m='ok = True\n')
        self.write('.gitignore', '.env\n')
        self.write('.env', 'KEY=1')
        self.write('m.py', 'ok = False\n')
        code, out = self.check(UNITTEST)
        self.assertIn('NEW FAIL', out)

    def test_an_npm_script_with_several_commands_may_hide_one(self):
        self.commit()
        self.write('package.json', '{"scripts": {"test": "sh t.sh && sh lint.sh"}}')
        self.write('t.sh', 'printf "not ok 1 - adds\\n  error: 1\\n# tests 1\\n# fail 1\\n"; exit 1')
        self.write('lint.sh', 'exit 0')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Base')
        self.write('lint.sh', 'exit 1')
        self.assertEqual(self.check('npm test')[0], 1)
        self.assertEqual(self.check('npm test --silent')[0], 1)
        self.assertEqual(self.check('sh t.sh')[0], 0)

    def test_every_line_of_the_qt_messages_counts(self):
        def title(text, char='-'):
            return f'{char} {text} {char}'.center(80, char) + '\n'

        def failure(messages, name='adds'):
            block = title('Captured Qt messages') + ''.join(f'    {m}\n' for m in messages) if messages else ''
            return title(name, '_') + 't.py:5: Failure: Qt messages with level WARNING or above emitted\n' + block

        def report(*parts, names=('adds',), start=title('FAILURES', '=')):
            return (start + ''.join(parts) + title('short test summary info', '=') + ''.join(f'FAILED t.py::{n}\n' for n in names)
                    + f'{len(names)} failed in 1.00s\n')
        many = [f'QtWarningMsg: old {n}' for n in range(8)]
        one, first = ['QtWarningMsg: a'], [failure(['QtWarningMsg: x'], f'adds_{n}') for n in range(7)]
        names = [f'adds_{n}' for n in range(7)] + ['adds']
        cases = [  # before, now, may it count as the old failure?
            (report(failure(many)), report(failure(many)), True),
            (report(failure(many)), report(failure([*many[:-1], 'QtWarningMsg: new'])), False),
            (report(failure([*one, 'line 1'])), report(failure([*one, 'line 2'])), False),
            (report(failure([*one, 'xx'])), report(failure([*one, 'EE'])), False),
            (report(failure(one)), report(failure([*one, 'QtCriticalMsg: b'])), False),
            (report(failure(one), title('Captured log call'), 'DEBUG 1\n'), report(failure(one), title('Captured log call'), 'DEBUG 2\n'), True),
            (report(*first, failure(one), names=names), report(*first, failure(['QtWarningMsg: b']), names=names), False),
            (report(failure([])), report(failure([])), False),  # the report does not show the messages
            (failure(one) + 'FAILED t.py::adds\n1 failed in 1.00s\n',) * 2 + (False,),  # no sure end
            (report(failure(one), '...F\n', start=''), report(failure(one), '.....F\n', start=''), True)]  # pytest-instafail
        for kind in ('adds', 'ERROR at setup of adds', 'adds[' + 'x' * 90 + ']'):  # a test of the same name in another file fails for another reason
            name = kind.split()[-1]
            both = [report(title(kind, '_') + f'E   assert {n} == 2\n', failure(one, name), names=(name, f'x::{name}')).replace(
                't.py::x::', 'u.py::') for n in (1, 3)]
            cases.append((*both, False))
        cut_off = [report(failure(one), names=('adds', 'x::adds'), start='').replace('t.py::x::', 'u.py::') for _ in range(2)]
        cases.append((*cut_off, False))  # "| tail" removed the other test of that name
        for trap in ('--- details ---', 'ERROR 1 near x', '=====', '--- Captured log call ---', '___ adds ___'):
            cases.append((report(failure([*one, trap, 'old'])), report(failure([*one, trap, 'new'])), False))
        self.commit()
        for before, now, same in cases:
            with self.subTest(now=now):
                command = self.output(before)
                self.git('add', '-A')
                self.git('commit', '-q', '--allow-empty', '-m', 'Report')
                self.output(now)
                code, out = self.check(command)
                self.assertEqual(('OLD FAIL' in out, code), (same, int(not same)), out)

    def test_errors_of_every_runner_are_compared(self):
        reports = dict(
            node="not ok 1 - adds\n  ---\n  error: '{} == 2'\n# tests 1\n# fail 1\n",
            node_spec='✖ adds (1.2ms)\n  AssertionError [ERR_ASSERTION]: {} == 2\nℹ tests 1\nℹ fail 1\n',
            pytest='____ adds ____\nE   assert {} == 2\nt.py:4: AssertionError\n=== short test summary info ===\nFAILED t.py::adds\n=== 1 failed in 1.00s ===\n',
            jest='FAIL a.test.js\n  ● m › adds\n\n    Expected: 2\n    Received: {}\nTests:       1 failed, 1 total\n',
            vitest=' FAIL  a.test.ts > adds\nAssertionError: expected {} to be 2\n Test Files  1 failed (1)\n      Tests  1 failed (1)\n',
            go='--- FAIL: TestAdd (0.00s)\n    a_test.go:5: got {}\nFAIL\nFAIL\texample.com/m\t0.2s\n',
            cargo="test adds ... FAILED\n---- adds stdout ----\nthread 'adds' panicked at a.rs:5:9:\n  left: {}\n right: 2\ntest result: FAILED. 0 passed; 1 failed\n")
        self.commit()
        for runner, text in reports.items():
            with self.subTest(runner):
                command = self.output(text.format(1))
                self.git('add', '-A')
                self.git('commit', '-q', '-m', 'Report')
                code, out = self.check(command)
                if runner == 'go':
                    # The error is readable, but a text summary can hide skipped tests.
                    self.assertEqual(code, 1, out)
                    self.assertIn('failed before too', out)
                    self.assertIn('go test -json', out)
                else:
                    self.assertEqual(code, 0, out)
                self.output(text.format(3))
                code, out = self.check(command)
                self.assertEqual(code, 1, out)
                self.assertIn('another reason', out)

    def test_an_old_failure_does_not_hide_a_later_command(self):
        case = CASE + '    def test_a(self): self.assertTrue({})\n'
        self.commit(test_a=case.format('False'), test_b=case.format('True'))
        self.write('test_b.py', case.format('False'))
        for form in ('{0} test_a && {0} test_b', '{0} test_a; {0} test_b', '{0} test_a || {0} test_b', 'sh -c "{0} test_a; {0} test_b"'):
            code, out = self.check(form.format(f'{sys.executable} -m unittest'))
            self.assertEqual(code, 1, out)
        self.assertIn('OLD FAIL', self.check(f'cd . && {sys.executable} -m unittest test_a')[1])

    def test_old_assertion_with_a_new_exit_status(self):
        self.write('run.sh', f'{UNITTEST} test_a\nexit 1\n')
        self.commit(test_a=CASE + '    def test_a(self): self.fail("same")\n')
        self.write('run.sh', f'{UNITTEST} test_a\nexit 3\n')
        code, out = self.check('sh run.sh')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)
        self.assertIn('exit 3', out)
        self.assertNotIn('OLD FAIL', out)

    def test_a_lost_exit_status_is_not_ok(self):
        self.commit()
        for command in ('false | tail -5', 'false || true', 'false; true', 'sh -c "exit 1" | cat'):
            code, out = self.check(command)
            self.assertEqual(code, 1, command + out)
            self.assertIn('UNKNOWN', out)
        self.assertEqual(self.check('echo "a | b; c"')[0], 0)

    def test_the_base_run_cannot_change_real_dependencies(self):
        self.commit()
        self.write('.gitignore', 'node_modules/\n')
        self.write('node_modules/dep/index.js', 'x')
        self.check('rm -rf node_modules/dep; rm -f node_modules/*; false')
        self.write('node_modules/dep/index.js', 'x')
        self.check('test -d .git || rm -rf node_modules/dep; false')
        self.assertTrue((self.repo / 'node_modules/dep/index.js').exists())

    def test_an_install_command_never_runs_on_the_base(self):
        self.commit()
        code, out = self.check('npm ci --offline --ignore-scripts && false')
        self.assertEqual(code, 1, out)
        self.assertIn('installs', out)

    def test_an_editable_install_elsewhere_makes_the_base_useless(self):
        self.broken_now()
        site = self.repo.parent / 'venv/lib/python3.11/site-packages'
        site.mkdir(parents=True)
        (site / 'project.pth').write_text(str(self.repo) + '\n')
        with patch.dict(os.environ, VIRTUAL_ENV=str(self.repo.parent / 'venv')):
            code, out = self.check(f'cd a && {UNITTEST}')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)

    def test_repaired_tap_test_counts_as_run(self):
        other = 'not ok 2 - b\n  error: bad\n# tests 2\n# fail '
        cmd = self.output('not ok 1 - a\n  error: bad\n' + other + '2')
        self.commit()
        for first, status in (('ok 1 - a', 0), ('ok 1 - c', 1), ('ok 1 - a # SKIP', 1)):
            with self.subTest(first=first):
                self.output(first + '\n' + other + '1')
                code, out = self.check(cmd)
                self.assertEqual(code, status, out)
                self.assertIn('old test names not checked: a' if status else 'CLEAN', out)

    def test_named_passes_in_failing_reports(self):
        for name, report in (
                ('sum > a', '# Subtest: sum\n    ok 1 - a\n    not ok 2 - b\nnot ok 1 - sum'),
                ('sum > a', '▶ sum\n  ✔ a (1.2ms)\n  ✖ b (2ms)\n✖ sum (4ms)'),
                ('x.test.js > sum › a', 'FAIL x.test.js\n  sum\n    ✓ a (3 ms)\n    ✕ b\n  ● sum › b'),
                ('x.test.ts > sum > a', ' ✓ x.test.ts > sum > a 3ms\n FAIL  x.test.ts > sum > b\n Test Files  1 failed'),
                ('x.test.ts > a', ' ❯ x.test.ts (2 tests | 1 failed) 4ms\n   ✓ a 1ms\n FAIL  x.test.ts > b\n Test Files  1 failed'),
                ('t.py::T::test_a', 'test_a (t.T.test_a) ... ok\nFAIL: test_b (t.T.test_b)'),
                ('shop.test/p TestA', '--- PASS: TestA (0.01s)\n--- FAIL: TestB (0.01s)\nFAIL\tshop.test/p\t0.1s'),
                ('sum::a', 'test sum::a ... ok\ntest sum::b ... FAILED')):
            with self.subTest(name=name, report=report):
                result = CHECK.read(report, '', 1)
                self.assertTrue(result['failed'])
                self.assertIn(name, result['executed'])

    def test_node_names_keep_their_group(self):
        report = '▶ {0}\n  ✖ empty (1ms)\n✖ {0} (2ms)\nℹ tests 1\nℹ fail {1}\n\n✖ failing tests:\n\ntest at a.js:1:1\n✖ empty (1ms)\n  Error\n'
        self.commit(report__txt=report.format('add', 1))
        old = CHECK.read(report.format('add', 1), 'node --test')
        new = CHECK.read(report.format('sub', 1), 'node --test')
        self.assertEqual([list(r['failed']) for r in (old, new)], [['add > empty'], ['sub > empty']])
        self.assertEqual(new['unnamed'], 0)
        both = CHECK.read(report.format('add', 1) + '\n> b@1 test\n' + report.format('sub', 1), 'npm test --workspaces')
        self.assertEqual(list(both['failed']), ['add > empty', 'sub > empty'])

    def test_a_missing_local_file_on_the_base_is_another_reason_for_every_runner(self):
        self.commit()
        self.write('.gitignore', 'data.txt\n')
        self.write('data.txt', '')
        self.write('state', 'ok')
        self.write('run.sh', """cat data.txt && grep -q ok state && exit 0
printf 'not ok 1 - adds\\n  error: 1\\n# tests 1\\n# fail 1\\n'; exit 1""")
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Base')
        self.write('state', 'bad')
        code, out = self.check('sh run.sh')
        self.assertEqual(code, 1, out)
        self.assertIn('only the base run said', out)

    def test_unittest_messages_come_from_the_traceback(self):
        text = """======
ERROR: test_a (t.T.test_a)
Adds two numbers.
------
Traceback (most recent call last):
  File "t.py", line 3, in test_a
KeyError: 'x'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "t.py", line 5, in test_a
ValueError: no
more text

------
Ran 1 test in 0.1s

FAILED (errors=1)
"""
        self.assertEqual(CHECK.read(text, '')['failed'], {'test_a (t.T.test_a)': text[text.index('Traceback'):text.index('------\nRan') - 1]})

    def test_a_long_log_is_read_quickly(self):
        text = ''.join(f'log line of adds{n % 60}\n' for n in range(60000))
        text += ''.join(f"not ok {n} - adds{n}\n  error: 'no {n}'\n" for n in range(60)) + '# tests 60\n# fail 60\n'
        started = time.time()
        self.assertEqual(CHECK.read(text, '')['failed']['adds59'], "  error: 'no 59'")
        self.assertLess(time.time() - started, 10)

    def test_a_pipe_keeps_the_failure(self):
        self.commit()
        self.write('all.sh', 'printf "# tests 1\\n# fail 0\\n"; exit 1')
        self.assertEqual(self.check('sh all.sh | tail -20')[0], 1)
        self.assertEqual(self.check('printf "# tests 1\\n# fail 0\\n" | tail -20')[0], 0)

    def test_an_editable_install_behind_a_tool_path(self):
        self.broken_now()
        venv = self.repo.parent / 'venv'
        site = venv / 'lib/python3.11/site-packages'
        site.mkdir(parents=True)
        (site / 'project.pth').write_text(str(self.repo) + '\n')
        (venv / 'bin').mkdir()
        (venv / 'bin/activate').write_text('')
        (venv / 'bin/tool').symlink_to(sys.executable)
        for command in (f'"{venv}/bin/tool" -m unittest', f'. "{venv}/bin/activate" && {UNITTEST}'):
            code, out = self.check(f'cd a && {command}')
            self.assertEqual(code, 1, out)
            self.assertIn('editable install', out)

    def test_ordinary_commands_run_on_the_base(self):
        for command in ('npm test', 'npm run ci', 'npm test -- add.test.js', 'cd api && python3 -m pytest -q t.py 2>&1 | tail -20',
                        'PYTHONPATH=lib python3 -m pytest -q', 'cd web && npx vitest run', 'cargo test', 'go test ./...'):
            self.assertIsNone(CHECK.reason_against_base(command, self.repo, self.repo, {'PATH': '/nowhere'}), command)
            self.assertLessEqual(set(CHECK.operators(command)), {'|'}, command)
        for command in ('npm ci', 'cd web && npm install x', 'pip3 install -e .', 'uv sync', 'npm --prefix web ci'):
            self.assertIn('installs', CHECK.reason_against_base(command, self.repo, self.repo, {'PATH': '/nowhere'}))

    def test_folders_that_cannot_be_read_do_no_harm(self):
        self.commit()
        closed = self.repo.parent / 'closed'
        (closed / 'a').mkdir(parents=True)
        closed.chmod(0)
        self.addCleanup(closed.chmod, 0o700)
        with patch.dict(os.environ, SOME_PATH=f'{closed}/a/b', VIRTUAL_ENV=f'{closed}/a'):
            code, out = self.check('exit 3')
        self.assertIn('UNKNOWN', out)
        self.assertNotIn('Traceback', out)

    def test_a_fresh_installation_of_the_skill_is_no_change(self):
        self.commit()
        own = self.repo / '.agents/skills/forkwing/scripts/check.py'
        self.write('.agents/skills/forkwing/SKILL.md', 'x')
        self.write('.agents/other.md', 'x')
        self.write('.agents/skills/forkwing/scripts/check.py', SCRIPT.read_text())
        done = subprocess.run([sys.executable, str(own), '--allow', 'src', 'true'], cwd=self.repo, text=True,
                              stdout=subprocess.PIPE, env=dict(os.environ, TMPDIR=str(self.tmp)))
        self.assertIn('Outside --allow (1): .agents/other.md\n', done.stdout)

    def test_a_task_whose_folder_is_gone_did_not_run(self):
        self.commit()
        folder = self.repo / 'gone'
        folder.mkdir()
        self.check('--task', '1', 'true', cwd=folder)
        folder.rmdir()
        code, out = self.check('--all')
        self.assertEqual(code, 1, out)
        self.assertIn('NOT RUN', out)

    def test_repeat_clean_round_until_a_new_task(self):
        self.commit(test_a=ADD.replace('self.fail()', 'pass').format('True'))
        self.check('--task', 'first', '--env', 'MARK', 'x y', '--', 'test "$MARK" = "x y"')
        self.check('--task', 'second', UNITTEST + ' test_a')
        for _ in range(2):
            code, out = self.check('--serial', '--all', '--model', 'small')
            self.assertEqual(code, 0, out)
            self.assertIn('ago', out)
            self.assertIn('[first]', out)
        self.write('test_a.py', ADD.replace('self.fail()', 'pass').format('False'))
        code, out = self.check('--serial', '--all', '--model', 'small')
        self.assertEqual(code, 1, out)
        self.assertIn('NEW FAIL [second]', out)
        self.assertEqual(json.loads((self.repo / '.git/forkwing-models.json').read_text()), {'small': [2, 2]})
        self.write('test_a.py', ADD.replace('self.fail()', 'pass').format('True'))
        self.check('--task', 'third', 'true')
        code, out = self.check('--all')
        self.assertEqual(code, 0, out)
        self.assertNotIn('[first]', out)
        self.assertNotIn('[second]', out)

    def test_folder_with_a_quote_works_for_tasks(self):
        self.commit()
        folder = self.repo / "it's"
        folder.mkdir()
        self.check('--task', '1', 'test "$(basename "$PWD")" = "it\'s"', cwd=folder)
        self.assertEqual(self.check('--all')[0], 0)

    def test_passing_command_and_new_import_error(self):
        self.commit(test_a=CASE + '    def test_ok(self): pass\n')
        code, out = self.check('--', UNITTEST)
        self.assertEqual((code, 'OK' in out, '1 test' in out), (0, True, True), out)
        self.write('test_b.py', 'import nothing_here\n')
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 1, out)
        self.assertIn('NEW', out)
        self.assertIn('test_b', out)

    def test_zero_tests_is_not_fine(self):
        self.commit()
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 1, out)
        self.assertIn('no tests', out)

    def test_unknown_runner_uses_the_exit_status(self):
        self.commit(state='')
        code, out = self.check('--', 'true', 'echo broken; exit 3')
        self.assertEqual(code, 1, out)
        self.assertIn('test count unknown', out)
        self.assertIn('UNKNOWN', out)  # fails here and before: nothing to compare
        self.assertIn('broken', out)
        self.write('flag', 'x')
        code, out = self.check('--', 'test ! -e flag')
        self.assertEqual(code, 1, out)
        self.assertIn('NEW', out)

    def test_command_that_cannot_run(self):
        self.commit()
        code, out = self.check('--', 'no-such-program-here')
        self.assertEqual(code, 1, out)
        self.assertIn('NOT RUN', out)

    def test_timeout_kills_child_processes(self):
        self.commit()
        start = time.monotonic()
        code, out = self.check('--timeout', '1', '--', 'sleep 30 & echo $! > child.pid; wait')
        self.assertEqual(code, 1, out)
        self.assertIn('time limit', out)
        self.assertLess(time.monotonic() - start, 20)
        self.assertGone(int((self.repo / 'child.pid').read_text()))

    def assertGone(self, pid):
        for _ in range(50):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        self.fail('process still runs')

    def test_interruption_cleans_up(self):
        self.commit()
        process = subprocess.Popen([sys.executable, str(SCRIPT), '--', 'sleep 30 & echo $! > child.pid; wait'],
                                   cwd=self.repo, env=dict(os.environ, TMPDIR=str(self.tmp)),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        pid = self.repo / 'child.pid'
        for _ in range(100):
            if pid.exists() and pid.read_text().strip():
                break
            time.sleep(0.1)
        process.send_signal(signal.SIGTERM)
        self.assertNotEqual(process.wait(20), 0)
        self.assertGone(int(pid.read_text()))
        self.assertEqual([p.name for p in self.tmp.glob('*/*')], ['logs'])

    def test_temporary_copy_goes_and_logs_stay(self):
        self.commit()
        _, out = self.check('--', 'echo hello; false', 'echo "$TMPDIR"; false')
        logs = Path(re.search(r'logs: (.+)', out).group(1))
        self.assertEqual([p.name for p in logs.parent.iterdir()], ['logs'])
        texts = [p.read_text() for p in sorted(logs.iterdir())]
        self.assertEqual(len(texts), 4)
        self.assertEqual(len(set(texts)), 3)  # hello twice, a separate TMPDIR for each of the other runs
        self.assertIn('hello\n', texts)

    def test_base_that_cannot_run_leaves_it_unknown(self):
        self.commit(test_a=CASE + '    def test_a(self): import local\n')
        self.write('.gitignore', 'local.py\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Ignore')
        self.write('local.py', '')
        self.write('test_a.py', CASE + '    def test_a(self): import local; self.fail()\n')
        # In the base copy the ignored module is missing, so the same test fails there for another reason.
        code, out = self.check('--', f'test -e local.py || exit 7; {UNITTEST}')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)

    def test_absolute_project_paths_point_into_the_base_copy(self):
        self.commit(test_a=CASE + '    def test_a(self): pass\n')
        self.write('test_a.py', CASE + '    def test_a(self): self.fail()\n')
        code, out = self.check('--', f'cd {shlex.quote(str(self.repo))} && {UNITTEST}')
        self.assertEqual(code, 1, out)
        self.assertIn('new: test_a', out)

    def test_subfolder_env_and_ignored_dependencies(self):
        self.commit(web__keep='')
        self.write('.gitignore', 'node_modules/\n')
        self.write('web/node_modules/dep', 'x')
        code, out = self.check('--env', 'MARK', 'x y', '--', 'test -e node_modules/dep && test "$MARK" = "x y"',
                               cwd=self.repo / 'web')
        self.assertEqual(code, 0, out)
        self.assertTrue((self.repo / 'web/node_modules/dep').exists())

    def test_dependencies_that_point_back_are_not_linked(self):
        self.commit(pkg__keep='')
        self.write('.gitignore', 'node_modules/\n.venv/\n')
        (self.repo / 'node_modules').mkdir()
        (self.repo / 'node_modules/pkg').symlink_to('../pkg')
        self.write('.venv/lib/python3.11/site-packages/me.pth', f'{self.repo}/pkg\n')
        _, out = self.check('--', 'ls -d node_modules .venv; false')
        self.assertIn('node_modules/ is not in the base copy', out)
        self.assertIn('.venv/ is not in the base copy', out)

    def test_changed_and_untracked_files_and_allowed_paths(self):
        self.commit(src__a='x = 1\n', docs__b='x = 1\n')
        self.write('src/a.py', 'x = 2\n')
        self.write('docs/b.py', 'x = 2\n')
        self.write('src/new file.py', '')
        self.write('other.txt', '')
        code, out = self.check('--allow', 'src', '--', 'true')
        self.assertEqual(code, 1, out)
        self.assertIn('Changed (4)', out)
        outside = out.split('Outside --allow')[1]
        self.assertIn('other.txt', outside)
        self.assertIn('docs/b.py', outside)
        self.assertNotIn('src/', outside)
        code, out = self.check('--allow', '.', '--', 'true')
        self.assertEqual(code, 0, out)

    def test_nothing_is_written_to_the_project(self):
        self.commit(test_a=CASE + '    def test_a(self): pass\n')
        before = sorted(p for p in self.repo.rglob('*'))
        self.check('--', UNITTEST)
        self.assertEqual(sorted(self.repo.rglob('*')), before)

    def test_without_git_or_without_commits(self):
        code, out = self.check('--', 'true')
        self.assertEqual(code, 0, out)
        self.assertIn('no Git', out)
        code, out = self.check('--', 'false')
        self.assertIn('UNKNOWN', out)
        self.git('init', '-q')
        self.write('a.txt', '')
        code, out = self.check('--', 'true')
        self.assertEqual(code, 0, out)
        self.assertIn('no commit', out)
        self.assertIn('a.txt', out)

    def test_task_without_git(self):
        for args in [('--task', 'one', 'true'), ('--all',)]:
            code, out = self.check(*args)
            self.assertEqual(code, 0, out)
            self.assertTrue(out.startswith('OK '), out)
        self.assertEqual(self.check('--all')[0], 0)

    def test_wrong_base_is_an_error(self):
        self.commit()
        code, out = self.check('--base', 'nothing', '--', 'true')
        self.assertEqual(code, 2, out)

    def logs(self, out):
        return sorted(p.name for p in Path(re.search(r'logs: (.+)', out).group(1)).iterdir())

    def test_passing_commands_write_no_base_copy(self):
        self.commit()
        code, out = self.check('--', 'true', 'true')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.logs(out), ['1-now.log', '2-now.log'])

    def test_only_failing_commands_run_on_the_base(self):
        self.commit()
        _, out = self.check('--', 'true', 'false')
        self.assertEqual(self.logs(out), ['1-now.log', '2-base.log', '2-now.log'])

    def test_new_test_files_do_not_spoil_the_base_run(self):
        report = ('echo "____ a ____"; echo "E   assert x"; echo "tests/old_test.py:4: AssertionError"; echo "=== short test summary info ==="; '
                  'echo "FAILED tests/old_test.py::a - x"; echo "1 failed in 1.0s"')
        script = f'for f in "$@"; do test -e "$f" || {{ echo "ERROR: file not found: $f"; exit 4; }}; done; {report}; exit 1'
        self.commit()
        # Another project has a file of the same name, which must not count.
        for name, text in {'a/run.sh': script, 'a/tests/old_test.py': '', 'b/tests/new_test.py': ''}.items():
            self.write(name, text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Tests')
        self.write('a/tests/new_test.py', '')
        code, out = self.check('--', 'cd a && sh run.sh tests/old_test.py tests/new_test.py')
        # The wrapper reports the old failure but only checks that the new file exists.
        # Without a known runner we cannot say its tests ran.
        self.assertEqual(code, 3, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)
        self.assertIn('OLD FAIL', out)
        self.assertIn('not run (2): a/tests/new_test.py, a/tests/old_test.py', out)

    def test_new_test_file_that_cannot_load_is_new(self):
        self.commit()
        self.write('tests/new_test.py', '')
        report = '=== short test summary info ===\nERROR tests/new_test.py\n1 error in 0.1s\n'
        code, out = self.check('--', self.output(report, 2))
        self.assertEqual(code, 1, out)
        self.assertIn('NEW FAIL', out)

    def test_refused_write_below_home_runs_again_with_a_temporary_home(self):
        home = Path.home()
        body = ("    def test_a(self):\n        import os, pathlib\n        home = os.environ['HOME']\n"
                f"        if home == {str(home)!r}: raise PermissionError(1, 'Operation not permitted', home + '/.tool')\n"
                "        (pathlib.Path(home) / '.tool').mkdir()\n        self.assertTrue({})\n")
        self.commit(test_a=CASE + body.format('False'))
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 0, out)  # it fails for the same reason on the base, which gets a home too
        self.assertIn('OLD FAIL', out)
        self.write('test_a.py', CASE + body.format('True'))
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 0, out)
        self.assertIn('OK', out)
        self.assertIn('Related: ran 1 more test file', out)
        self.assertIn('1, related ran with a temporary home', out)
        self.assertFalse((home / '.tool').exists())

    def test_a_test_that_reads_git_sees_a_repository_on_the_base_too(self):
        body = ('    def test_a(self):\n        import subprocess\n        def git(*a): return subprocess.check_output(["git", *a], text=True)\n'
                '        self.fail(git("log", "-1", "--format=%s") + git("branch", "--show-current") + git("status", "--short"))\n')
        self.commit(test_a=CASE + body)
        self.git('checkout', '-q', '-b', 'work')
        code, out = self.check('--', f'{UNITTEST} test_a')
        self.assertEqual(code, 0, out)
        self.assertIn('OLD FAIL', out)
        self.assertNotIn('another reason', out)
        base = next(self.tmp.glob('fw-check-*/logs/1-base.log')).read_text()
        self.assertRegex(base, r'AssertionError: Start\nwork\n\n')
        self.git('checkout', '-q', '--detach')
        self.assertIn('OLD FAIL', self.check(f'{UNITTEST} test_a')[1])

    def test_a_path_from_the_main_folder_is_explained_and_not_followed(self):
        """Following it could test another folder with the same name, when the right one is deleted."""
        self.commit(api__test_a=ADD.format('True'), web__api__test_b=ADD.format('True'), web__test_c=ADD.format('True'))
        self.write('api/test_a.py', ADD.format('True') + '# edited')
        code, out = self.check('--allow', 'api', f'cd web && {UNITTEST}', cwd=self.repo / 'web')
        self.assertEqual(code, 1, out)
        self.assertIn('Note: no web in web, where you are.', out)
        self.assertIn('Outside --allow (1): api/test_a.py', out)
        self.git('rm', '-qr', 'web/api')
        code, out = self.check('--allow', 'api', f'cd api && {UNITTEST}', cwd=self.repo / 'web')
        self.assertEqual(code, 1, out)
        self.assertIn('Note: no api in web, where you are.', out)
        self.assertIn('api/test_a.py', out.split('Outside --allow')[1])
        for cwd, command in ((self.repo, 'cd web && true'), (self.repo / 'web', 'cd missing && true'), (self.repo / 'web', 'cd . && true')):
            self.assertNotIn('where you are', self.check(command, cwd=cwd)[1])
        self.assertNotIn('Traceback', self.check('--allow', 'a' * 300, 'true', cwd=self.repo / 'web')[1])
        with patch.dict(os.environ, GIT_DIR=str(self.repo / '.git'), GIT_WORK_TREE=str(self.repo)):
            code, out = self.check('--allow', 'web', 'true', cwd=self.tmp)  # a folder outside the repository
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)

    def test_the_base_copy_reads_shallow_and_sha256_history(self):
        body = '    def test_a(self):\n        import subprocess\n        self.fail(subprocess.check_output(["git", "log", "--format=%s"], text=True))\n'
        self.git('init', '-q', '--object-format=sha256')
        self.commit(test_a=CASE + body)
        self.assertIn('OLD FAIL', self.check(f'{UNITTEST} test_a')[1])
        self.git('commit', '-q', '--allow-empty', '-m', 'Two')
        shallow = self.repo.parent / 'shallow'
        subprocess.run(['git', 'clone', '-q', '--depth=1', f'file://{self.repo}', str(shallow)], check=True)
        self.assertIn('OLD FAIL', self.check(f'{UNITTEST} test_a', cwd=shallow)[1])

    def test_git_commands_of_the_base_run_leave_the_project_alone(self):
        body = ('    def test_a(self):\n        import subprocess\n'
                '        subprocess.check_call(["git", "tag", "from-" + ("base" if "fw-check" in __file__ else "now")])\n        self.fail()\n')
        self.commit(test_a=CASE + body)
        code, out = self.check('--', f'{UNITTEST} test_a')
        self.assertIn('OLD FAIL', out)
        tags = subprocess.check_output(['git', 'tag'], cwd=self.repo, text=True).split()
        self.assertEqual(tags, ['from-now'])

    def test_submodules_are_named_when_the_base_runs(self):
        self.commit()
        self.write('.gitmodules', '')
        _, out = self.check('--', 'false')
        self.assertIn('submodules are not in the base copy', out)

    def test_output_is_bounded(self):
        names = ''.join(f'    def test_{i:03}(self): self.fail("y" * 999)\n' for i in range(200))
        self.commit()
        self.write('test_many.py', CASE + names)
        for i in range(100):
            self.write(f'f{i}', '')
        code, out = self.check('--', UNITTEST)
        self.assertEqual(code, 1)
        self.assertLess(len(out), 2500, out)
        self.assertIn('200', out)

    def test_pytest_report(self):
        self.commit()
        command = self.output(
            '=========================== short test summary info ============================\n'
            'FAILED t/test_x.py::test_d[a b] - assert 0\n'
            'ERROR t/test_x.py::test_c - ValueError: x\n'
            '2 failed, 1 passed, 1 error in 0.02s\n')
        code, out = self.check('--', command)
        self.assertEqual(code, 1)
        # One of the two failures has no name, so this can never pass as old.
        self.assertIn('without a name', out)

    def test_runner_reports(self):
        reports = dict(
            pytest=('=== short test summary info ===\nFAILED t.py::a - x\n==== 1 failed, 2 passed in 1.00s ====\n', 't.py::a'),
            jest=('FAIL src/a.test.js\n  ● math › adds\n\n    expect\nTests:       1 failed, 2 passed, 3 total\n',
                  'src/a.test.js > math › adds'),
            vitest=(' FAIL  src/a.test.ts > math > adds\n Test Files  1 failed (1)\n      Tests  1 failed | 2 passed (3)\n',
                    'src/a.test.ts > math > adds'),
            node=('not ok 1 - adds\n# tests 3\n# pass 2\n# fail 1\n', 'adds'),
            go=('--- FAIL: TestAdd (0.00s)\n    a_test.go:5: no\nFAIL\nFAIL\texample.com/m\t0.2s\nok  \texample.com/n\t0.1s\n',
                'example.com/m TestAdd'),
            cargo=('test tests::adds ... FAILED\ntest result: FAILED. 2 passed; 1 failed; 0 ignored\n', 'tests::adds'),
            cargo_quiet=('tests::adds --- FAILED\ntest result: FAILED. 2 passed; 1 failed; 0 ignored\n', 'tests::adds'))
        self.commit()
        for runner, (text, name) in reports.items():
            with self.subTest(runner):
                code, out = self.check('--', self.output(text))
                # The base copy has no report.txt, so whether it is new stays unknown, except for new test files.
                self.assertIn(name, out)
                self.assertEqual(code, 1)

    def test_old_failures_from_saved_reports(self):
        text = ' FAIL  a.test.ts > adds\nError: no\n Test Files  1 failed (1)\n      Tests  1 failed | 2 passed (3)\n'
        self.commit()
        command = self.output(text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Report')
        code, out = self.check('--', command)
        self.assertEqual(code, 0, out)
        self.assertIn('OLD', out)

    def test_old_failure_that_stops_the_run_is_not_fine(self):
        self.commit()
        command = self.output('___ ERROR collecting t/test_y.py ___\nE   no\n=== short test summary info ===\nERROR t/test_y.py\n'
                              '!!!!!! Interrupted: 1 error during collection !!!!!!\n1 error in 0.04s\n', 2)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Report')
        code, out = self.check('--', command)
        self.assertEqual(code, 1, out)
        self.assertIn('NOT RUN', out)

    def test_recognised_failure_counts_even_with_status_zero(self):
        self.commit()
        code, out = self.check('--', self.output('not ok 1 - adds\n# tests 1\n# fail 1\n', 0))
        self.assertEqual(code, 1, out)

    USER = CASE + '    def test_a(self):\n        import m\n        self.assertEqual(m.one(), {})\n'

    def related(self, *command, **files):
        """Change m.py from 1 to 2 and check with a command that runs test_a only."""
        self.commit(m='def one():\n    return 1\n', test_a=CASE + '    def test_a(self): pass\n', **files)
        self.write('m.py', 'def one():\n    return 2\n')
        return self.check(*(command or (f'{UNITTEST} test_a',)))

    def test_a_test_of_the_changed_file_that_nobody_ran_is_found(self):
        code, out = self.related(test_b=self.USER.format(1), test_c=CASE + '    def test_c(self): self.fail()\n')
        self.assertEqual(code, 1, out)
        self.assertIn('OK       [1]', out)
        self.assertRegex(out, r'NEW FAIL \[related\]')
        self.assertIn('new: test_a (test_b.T', out)
        self.assertNotIn('test_c', out)  # it does not use the changed file
        self.assertIn('Result: 1 NEW FAIL', out)

    def test_related_reason_changes(self):
        code, out = self.related(test_b=self.USER.replace('m.one()', '1 + (0 if m.one() == 1 else None)').format(3))
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)
        self.assertIn('TypeError', out)
        self.assertIn('AssertionError', out)

    def test_skips_count_across_related_batches(self):
        skip = self.USER.replace('self.assertEqual(m.one(), {})', 'self.skipTest(str(m.one()))')
        self.related('--task', 'one', UNITTEST + ' test_a',
                     **{f'test_{i}': skip if i in (0, 5) else self.USER.format('m.one()') for i in range(7)})
        code, out = self.check('--serial', '--all', '--model', 'small')
        self.assertEqual(code, 3, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)
        self.assertIn('2 skipped', out)
        self.assertFalse((self.repo / '.git/forkwing-models.json').exists())
        self.write('test_1.py', self.USER.format(1))
        code, out = self.check('--serial', '--all')
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith('PROBLEMS'), out)
        self.assertIn('2 skipped', out)
        self.assertIn('NEW FAIL', out)

    def test_skips_in_runner_summaries(self):
        for summary in ('1 passed, 1 skipped in 0.02s', 'Ran 2 tests in 0.02s\nOK (skipped=1)',
                        '# tests 2\n# skipped 1', 'Tests: 1 skipped, 1 passed, 2 total',
                        ' Test Files 1 passed\n Tests 1 passed | 1 skipped'):
            with self.subTest(summary=summary):
                self.assertEqual(CHECK.read(summary, '').get('skipped'), 1)

    def test_skip_needs_another_result_in_its_own_file(self):
        output = ('test_bill.py::test_total SKIPPED\ntest_cart.py::test_tax PASSED\n'
                  'SKIPPED [1] test_bill.py:4: no rates\n1 passed, 1 skipped in 0.1s')
        result = dict(CHECK.read(output, 'pytest'), status=0)
        self.assertFalse(CHECK.same_skips(result, result))

    def test_only_matching_pytest_skips_are_old(self):
        cmd = self.pytest_script("""echo 'test_a.py::test_ok PASSED'
echo "test_a.py::$(cat name) SKIPPED"
echo '=== short test summary info ==='
echo "SKIPPED [1] test_a.py:3: $(cat reason)"
echo '1 passed, 1 skipped in 0.1s'
""")
        self.write('name', 'test_bsd')
        self.write('reason', 'no collector')
        self.commit(test_a='def test_ok(): pass\ndef test_bsd(): pass\n')
        code, out = self.check(cmd + ' test_a.py')
        self.assertEqual(code, 0, out)
        self.assertIn('skipped on both versions', out)
        self.assertIn('test_a.py::test_bsd', out)
        for name, why in [('test_new', 'no collector'), ('test_bsd', 'new reason')]:
            self.write('name', name)
            self.write('reason', why)
            code, out = self.check(cmd + ' test_a.py')
            self.assertEqual(code, 3, out)
            self.assertIn('1 skipped', out)

    def test_related_pytest_skips_do_not_hide_the_file(self):
        cmd = self.pytest_script("""case "$*" in
*test_platform.py*)
echo 'test_platform.py::test_linux PASSED'
echo 'test_platform.py::test_bsd SKIPPED (no collector)'
echo '=== short test summary info ==='
echo 'SKIPPED [1] test_platform.py:5: no collector'
echo '1 passed, 1 skipped in 0.01s';;
*) echo 'test_a.py::test_a PASSED'; echo '1 passed in 0.01s';;
esac
""")
        code, out = self.related(cmd + ' test_a.py', test_platform='import m\ndef test_linux(): pass\ndef test_bsd(): pass')
        self.assertEqual(code, 0, out)
        self.assertIn('Related: ran 1 more', out)
        self.assertIn('skipped on both versions: test_platform.py::test_bsd', out)

    def test_missing_test_in_untouched_file_is_not_a_rename(self):
        cmd = self.pytest_script("""echo 'test_a.py::test_ok PASSED'
echo 'test_a.py::test_bsd SKIPPED'
if grep -q old m.py; then echo 'test_a.py::test_invoice PASSED'; n=2; else n=1; fi
echo '=== short test summary info ==='
echo 'SKIPPED [1] test_a.py:3: no collector'
echo "$n passed, 1 skipped in 0.1s"
""")
        self.commit(m='old = True', test_a='import m\ndef test_ok(): pass\ndef test_invoice(): pass')
        self.write('m.py', 'new = True')
        code, out = self.check(cmd + ' test_a.py')
        self.assertEqual(code, 1, out)
        self.assertIn('old test names not checked: test_a.py::test_invoice', out)

    def test_missing_parameter_and_failure_in_untouched_file(self):
        def report(eu='', other=False):
            failed = ['test_old'] + ['test_other'] * other
            return ('test_rate.py::test_rate[US] PASSED\n' + eu
                    + ''.join(f'___ {n} ___\nE   assert 0\nstock.py:9: AssertionError\n' for n in failed)
                    + '=== short test summary info ===\n'
                    + ''.join(f'FAILED test_rate.py::{n}\n' for n in failed)
                    + f'{len(failed)} failed, {1 + eu.count("PASSED")} passed in 0.1s')

        eu = 'test_rate.py::test_rate[EU] PASSED\n'
        fixed = 'test_rate.py::test_other PASSED\n'
        command = self.pytest_script("cat report.txt; exit 1")
        self.write('report.txt', report(eu, True))
        self.commit(test_rate='def test_rate(): pass\ndef test_other(): pass\ndef test_old(): pass')
        for text, missing in ((report(fixed), 'test_rate[EU]'), (report(eu), 'test_other'), (report(eu + fixed), '')):
            with self.subTest(missing=missing):
                self.write('report.txt', text)
                code, out = self.check(command)
                self.assertEqual(code, int(bool(missing)), out)
                if missing:
                    self.assertIn('old test names not checked: test_rate.py::' + missing, out)
        self.write('test_rate.py', 'def test_rate(): pass\ndef test_new(): pass\ndef test_old(): pass')
        self.write('report.txt', report(eu + 'test_rate.py::test_new[1] PASSED\n'))
        code, out = self.check(command)
        self.assertEqual(code, 0, out)
        self.assertIn('removed or renamed tests, look at them: test_rate.py::test_other', out)

    def test_related_non_tests_and_separate_targets(self):
        cmd = self.pytest_script("""case "$*" in
*test_other.py*)
echo '___ ERROR collecting test_other.py ___'
echo "E   ModuleNotFoundError: No module named 'plugin'"
echo '=== short test summary info ==='
echo 'ERROR test_other.py'
echo '1 error in 0.01s'
exit 1;;
*test_helpers.py*) echo 'no tests ran in 0.01s'; exit 5;;
esac
echo 'test_a.py::test_ok PASSED'
echo '1 passed in 0.01s'
""")
        helper = 'import m\ndef fixture(): return m.one()\n'
        code, out = self.related(cmd + ' test_a.py', test_helpers=helper,
                                 test_other='import m, plugin\ndef test_plugin(): pass',
                                 integration__targets__test_remote='import m\ndef test_live(): pass')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('CLEAN'), out)
        self.assertRegex(out, r'outside .*test_helpers.py.*test_other.py')
        self.assertIn('integration/targets/test_remote.py', out)
        self.write('test_helpers.py', helper + 'def test_hidden(): pass\n')
        code, out = self.check(cmd + ' test_a.py')
        self.assertEqual(code, 3, out)
        self.assertIn('Related, not run (1): test_helpers.py', out)

    def test_related_counts(self):
        self.related('--task', 'shop', UNITTEST + ' test_a', test_b=self.USER.format(1))
        code, out = self.check('--all', '--model', 'small')
        self.assertEqual(code, 1, out)
        counts = self.repo / '.git/forkwing-models.json'
        self.assertEqual(json.loads(counts.read_text()), {'small': [0, 1]})
        self.write('m.py', 'def one(): return 1')
        self.check('--all', '--model', 'small')
        self.assertEqual(json.loads(counts.read_text()), {'small': [0, 1]})

    def test_shared_caller_failure_counts_once(self):
        self.related('--task', 'shop', UNITTEST + ' test_a', test_b=self.USER.format(1))
        self.check('--task', 'tax', UNITTEST + ' test_a')
        code, out = self.check('--serial', '--all', '--model', 'small')
        self.assertIn('NEW FAIL [related]', out)
        self.assertEqual(code, 1)
        counts = self.repo / '.git/forkwing-models.json'
        self.assertEqual(json.loads(counts.read_text()), {'small': [0, 1]})

    def test_unknown_command_counts_neither_way(self):
        self.commit()
        self.check('--task', 'shop', 'false')
        code, out = self.check('--all', '--model', 'small')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)
        self.assertFalse((self.repo / '.git/forkwing-models.json').exists())

    def test_unknown_counts_neither_way(self):
        self.related('--task', 'shop', UNITTEST + ' test_a', test_b=self.USER.format(3))
        code, out = self.check('--all', '--model', 'small')
        self.assertEqual(code, 1, out)
        self.assertFalse((self.repo / '.git/forkwing-models.json').exists())

    def test_declared_runner(self):
        self.write('Makefile', 'test:\n\t@' + UNITTEST + ' test_a\n')
        self.related('--task', 'shop', '--runner', 'unittest', 'make test', test_b=self.USER.format(1))
        code, out = self.check('--all')
        self.assertEqual(code, 1, out)
        self.assertIn('new: test_a (test_b.T', out)
        self.assertEqual(self.check('--runner', 'unittest; touch BAD', 'make test')[0], 2)
        self.assertFalse((self.repo / 'BAD').exists())

    def test_missing_go(self):
        self.commit()
        self.write('shop.go', 'package shop')
        (self.tmp / 'git').symlink_to(shutil.which('git'))
        with patch.dict(os.environ, PATH=str(self.tmp)):
            code, out = self.check('go test -json ./...')
            self.assertIn('Go not checked', self.check('--alone', 'go test .')[1])
        self.assertIn('Go not checked', out)
        self.assertNotEqual(code, 0)

    def go_shop(self):
        self.write('go.mod', 'module shop.test\n\ngo 1.20\n')
        self.write('fee/rate.go', 'package fee\nconst Rate = 1')
        self.write('cart/cart_test.go', 'package cart\nimport ("testing"; "shop.test/fee")\n'
                   'func TestSmoke(t *testing.T) {}\n'
                   'func TestExternal(t *testing.T) { if !testing.Short() && fee.Rate != 1 { t.Fatal("ran external") } }')
        self.write('ping/ping_test.go', 'package ping\nimport "testing"\nfunc TestSmoke(t *testing.T) {}')
        self.commit()
        self.write('fee/rate.go', 'package fee\nconst Rate = 2')

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_short(self):
        self.go_shop()
        code, out = self.check('go test -json -short ./ping')
        self.assertEqual(code, 0, out)
        self.assertIn('Related: ran', out)

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_repeat(self):
        self.write('go.mod', 'module shop.test\n\ngo 1.20\n')
        source = ('package shop\nimport "testing"\nvar n int\n'
                  'func TestFee(t *testing.T) { n++; if n == 1 { t.Fatal("first") }; t.Fatal("second") }')
        self.write('fee_test.go', source)
        self.commit()
        self.write('fee_test.go', source.replace('second', 'different'))
        code, out = self.check('--alone', 'go test -json -count=2 .')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)
        self.assertIn('different', out)
        self.write('fee_test.go', source)
        self.assertIn('OLD FAIL', self.check('--alone', 'go test -json -count=2 .')[1])

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_filter(self):
        self.go_shop()
        with patch.dict(os.environ, GOFLAGS='-p=1 -run=TestSmoke'):
            code, out = self.check('go test -json ./ping')
        self.assertIn('Go not checked', out)
        self.assertIn('GOFLAGS', out)
        self.assertEqual(code, 1, out)
        config = self.tmp / 'goenv'
        config.write_text('GOFLAGS=-skip=TestExternal\n')
        with patch.dict(os.environ, GOENV=str(config)):
            os.environ.pop('GOFLAGS', None)
            self.assertIn('Go not checked', self.check('go test -json ./ping')[1])
        code, out = self.check('go test -json -skip=TestExternal ./ping')
        self.assertIn('Go not checked', out)
        self.assertNotIn('ran external', out)

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_deleted_package(self):
        self.go_shop()
        (self.repo / 'fee/rate.go').unlink()
        code, out = self.check('go test -json ./ping')
        self.assertEqual(code, 1, out)
        self.assertIn('shop.test/cart', out)
        self.assertIn('NEW FAIL', out)

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_needs_json_to_report_coverage(self):
        self.write('go.mod', 'module shop.test\n\ngo 1.20\n')
        self.write('fee_test.go', 'package fee\nimport "testing"\nfunc TestOK(t *testing.T) {}\n'
                   'func TestTax(t *testing.T) { t.Skip("later") }')
        self.commit()
        for flags in ('-v', '', '-json'):
            with self.subTest(flags=flags):
                code, out = self.check(f'go test {flags} .')
                self.assertTrue(out.startswith('INCOMPLETE'), out)
                self.assertNotEqual(code, 0)
                if flags:
                    self.assertIn('1 skipped', out)
                if flags != '-json':
                    self.assertIn('go test -json', out)
        code, out = self.check('--task', 'fee', 'go test -v .')
        self.assertIn('go test -json', out)

    def test_quiet_go_wrapper_cannot_prove_coverage(self):
        self.commit()
        code, out = self.check('--runner', 'go', 'true')
        self.assertEqual(code, 1, out)
        self.assertIn('go test -json', out)

    def test_go_incomplete_keeps_round(self):
        events = [dict(Package='p', Action=a, Test=t) for a, t in
                  [('start', ''), ('run', 'TestA'), ('pass', 'TestA'), ('pass', '')]]
        self.write('report', '\n'.join(map(json.dumps, events)))
        self.commit()
        self.write('fee.go', 'package fee')
        self.check('--task', 'fee', '--runner', 'go', 'cat report')
        code, out = self.check('--all')
        self.assertIn('Go not checked', out)
        again, text = self.check('--all')
        self.assertIn('[fee]', text)
        self.assertEqual((code, again), (1, 1))
        self.assertEqual(len(list((self.repo / '.git/forkwing').rglob('fee.open'))), 1)
        (self.repo / 'fee.go').unlink()
        self.assertEqual(self.check('--all')[0], 0)
        self.assertEqual(self.check('--all')[0], 0)

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_callers(self):
        self.write('go.mod', 'module shop.test\n\ngo 1.20\n')
        self.write('fee/rate.go', 'package fee\nconst Rate = 1')
        self.write('fee/rate_test.go', 'package fee\nimport "testing"\nfunc TestValid(t *testing.T) {}')
        self.write('cart/total.go', 'package cart\nimport "shop.test/fee"\nconst Total = fee.Rate + 1')
        self.write('bill/bill_test.go', 'package bill_test\nimport ("testing"; "shop.test/cart")\n'
                   'func TestTotal(t *testing.T) { if cart.Total != 2 { t.Fatal("wrong") } }')
        self.write('integration/x_test.go', 'package integration\nimport ("testing"; "shop.test/fee")\n'
                   'func TestLive(t *testing.T) { t.Fatal(fee.Rate) }')
        self.commit()
        self.write('fee/rate.go', 'package fee\nconst Rate = 2')
        code, out = self.check('cd fee && go test .')
        self.assertEqual(code, 1, out)
        self.assertIn('new: shop.test/bill TestTotal', out)
        self.assertNotIn('TestLive', out)
        self.assertIn('integration', out)
        self.write('fee/rate.go', 'package fee\nconst Rate = Missing')
        code, out = self.check('--runner', 'go', 'true')
        self.assertIn('NEW FAIL [related]', out)
        self.assertIn('undefined: Missing', out)

    def test_go_incomplete_build_or_package(self):
        events = [dict(ImportPath='dep', Action='build-output', Output='file.go:5: undefined: Amount'),
                  dict(ImportPath='dep', Action='build-fail'), dict(Package='p', Action='start'),
                  dict(Package='p', Action='fail', FailedBuild='dep')]
        text = '\n'.join(map(json.dumps, events))
        for log, code, expected in [(text, 0, ['p']), (text, 1, ['p', 'q']), (text + '\n{}', 1, ['p']),
                                    (text.split('\n', 1)[1], 1, ['p']), ('not json', 0, [])]:
            self.assertTrue(CHECK.read(log, 'go test -json', code, expected)['invalid'])
        self.assertEqual(CHECK.read(text, 'go test -json', 1)['failed'], {'p': events[0]['Output']})

    def test_go_tool_messages(self):
        events = [json.dumps(dict(Package='p', Action=a, Test=t)) for a, t in
                  [('start', ''), ('run', 'TestA'), ('pass', 'TestA'), ('pass', '')]]
        for i, line in [(0, 'warning: both GOPATH and GOROOT are the same directory'),
                        (2, 'go: downloading example.org/x v1.2.3'), (3, 'ld: warning: duplicate library')]:
            with self.subTest(line=line):
                log = '\n'.join(events[:i] + [line] + events[i:])
                self.assertEqual(CHECK.read(log, 'go test -json', 0, ['p'])['ran'], 1)
        for line, packages in [('FAIL', ['p', 'q']), ('  {"Action":', ['p'])]:
            log = '\n'.join(events + [line])
            self.assertTrue(CHECK.read(log, 'go test -json', 0, packages)['invalid'])
        warning = 'ld: warning: directory does not exist'
        self.write('report', '\n'.join(events + [warning]))
        log = self.tmp / 'go.log'
        result = CHECK.run('cat report', self.repo, os.environ, log, 5, self.repo, ['p'])
        self.assertIn(warning, result['tail'])
        self.assertIn(warning, log.read_text())
        self.assertFalse(result['missing'])

    def test_go_stream(self):
        def read(*events):
            data = [dict(Package='p', Action='start')]
            for event in events:
                action, _, name = event.partition(' ')
                if action == 'output':
                    data.append(dict(Package='p', Action=action, Test='TestA', Output=name))
                else:
                    data.append(dict(Package='p', Action=action, Test=name))
            return CHECK.read('\n'.join(map(json.dumps, data)), 'go test -json')
        self.assertEqual(read('run TestA', 'pass TestA', 'pass')['ran'], 1)
        self.assertEqual(read('run TestA', 'pass TestA', 'run TestB', 'fail TestB', 'fail')['executed'],
                         {'p TestA', 'p TestB'})
        panic = read('run TestA', 'output panic: missing amount', 'fail')
        self.assertEqual(panic['failed'], {'p TestA': 'panic: missing amount'})
        failed = read('run TestA', 'run TestA/sub', 'fail TestA/sub', 'fail TestA', 'fail')
        self.assertEqual(list(failed['failed']), ['p TestA/sub'])
        for events in [('run TestA', 'pass TestA'), ('run TestA', 'pass'), ('fail',), ('pass TestA', 'pass'),
                       ('run TestA', 'output signal: killed', 'fail TestA', 'fail'),
                       ('run TestA', 'output panic: test timed out after 1s', 'fail TestA', 'fail')]:
            self.assertTrue(read(*events)['invalid'], events)

    def test_mixed_go_cache(self):
        rows = [dict(Package='a', Action='start'), dict(Package='a', Action='run', Test='TestA'),
                dict(Package='a', Action='pass', Test='TestA'), dict(Package='a', Action='pass'),
                dict(Package='b', Action='start'), dict(Package='b', Action='output', Output='ok  b  (cached)'),
                dict(Package='b', Action='pass')]
        result = CHECK.read('\n'.join(map(json.dumps, rows)), 'go test -json', 0)
        self.assertEqual(CHECK.judge(dict(result, status=0, links=[], tail=[]), None, bool)[0], 'UNKNOWN')

    @unittest.skipUnless(shutil.which('go'), 'Go SDK missing')
    def test_go_integration_file(self):
        self.write('pay/integration_test.go', 'package pay\nimport _ "shop.test/fee"')
        self.go_shop()
        checks = [dict(folder=str(self.repo), command='go test -short ./ping', env=[])]
        more, left = CHECK.go_related(self.repo, [('M', 'fee/rate.go')], checks, 10, None)
        self.assertIn('pay', left)
        self.assertNotIn('shop.test/pay', more[0]['packages'])

    def test_cached_go_results_need_test_events(self):
        start = dict(Package='p', Action='start')
        cache = dict(Package='p', Action='output', Output='ok  p  (cached)')
        end = dict(Package='p', Action='pass')
        for tests in ([], [dict(Package='p', Test='TestA', Action=a) for a in ('run', 'pass')]):
            report = '\n'.join(map(json.dumps, [start, *tests, cache, end]))
            self.assertEqual(CHECK.read(report, 'go test -json', 0)['ran'], int(bool(tests)))

    def test_saved_broken_file_names(self):
        """Check reporting only. The published file has no patches or runner logs."""
        records = SCRIPT.parents[3] / 'docs/tests/broken-results.jsonl'
        for row in map(json.loads, records.read_text().splitlines()):
            if not row.get('broken'):
                continue
            names = row['broken']
            lines = ['=== short test summary info ===']
            for name in names:
                file = next(f for f in row['files'] if name.startswith(f[:-3].replace('/', '.')))
                lines.append('FAILED ' + file + name[len(file) - 3:].replace('.', '::'))
            lines.append(f'{len(names)} failed in 1.0s')
            report = dict(CHECK.read('\n'.join(lines), 'pytest'), status=1, links=[], missing=set())
            base = dict(CHECK.read('1 passed in 1.0s', 'pytest'), status=0, missing=set())
            verdict, details = CHECK.judge(report, base, lambda name: False)
            self.assertEqual(verdict, 'NEW FAIL')
            for path in row['check']['named']:
                self.assertIn('new: ' + path, '\n'.join(details))

    def test_related_tests_that_pass_or_failed_before_take_one_line(self):
        code, out = self.related(test_b=self.USER.format(2).replace('m.one()', 'max(2, m.one())'), test_c=self.USER.format(3).replace('m.one()', 'min(0, m.one())'))
        self.assertEqual(code, 0, out)
        self.assertIn('Related: ran 2 more test file(s) that use the changed code, nothing new fails. Failed before too', out)
        self.assertNotIn('[related]', out)

    def test_related_tests_are_found_through_one_other_file(self):
        code, out = self.related(n='from m import one\n', test_b=self.USER.format(1).replace('import m', 'import n as m'))
        self.assertEqual(code, 1, out)
        self.assertIn('test_b.T', out)

    def test_a_reported_test_needs_no_second_run(self):
        code, out = self.related(UNITTEST + ' -v', test_b=self.USER.format(2))
        self.assertEqual(self.logs(out), ['1-now.log'])
        self.assertNotIn('Related', out)
        code, out = self.check('--task', '1', f'{UNITTEST} test_a')
        self.assertNotIn('Related', out)

    def test_coverage_npm_script_runs_only_one_file(self):
        self.write('package.json', '{"scripts":{"test":"node --test app.test.js"}}')
        self.write('app.test.js', "require('node:test')('app', () => {})")
        self.write('invoice.test.js', "require('node:test')('invoice', () => require('assert').equal(require('./price'), 1))")
        self.write('price.js', 'module.exports = 1')
        self.commit()
        self.write('price.js', 'module.exports = 2')
        code, out = self.check('npm test')
        self.assertEqual(code, 3, out)
        self.assertIn('Related, not run (1): invoice.test.js', out)
        code, out = self.check('--runner', 'node', 'npm test')
        self.assertEqual(code, 1, out)
        self.assertIn('NEW FAIL [related]', out)

    def test_coverage_unittest_discovery_ignores_a_caller(self):
        code, out = self.related(UNITTEST + ' discover', invoice_test=self.USER.format(1))
        self.assertEqual(code, 1, out)
        self.assertIn('new: test_a (invoice_test.T', out)

    def invoice_settings(self, fast=False):
        self.write('pytest.ini', '[pytest]\naddopts = -m "not slow"\nmarkers = slow\n')
        invoice = 'import pytest, m\n@pytest.mark.slow\ndef test_total(): assert m.one() == 1\n'
        if fast:
            invoice += 'def test_fast(): assert m.one() > 0\n'
        self.commit(m='def one(): return 1', test_invoice=invoice, test_cart='import m\ndef test_cart(): assert m.one() > 0',
                    test_start='def test_start(): pass')
        self.write('m.py', 'def one(): return 2')
        if shutil.which('pytest'):
            return 'pytest'
        # Replay the same reports on machines without pytest.
        self.write('bin/pytest', """#!/bin/sh
passed=0
for f in "$@"; do
  case "$f" in
    test_invoice.py) slow='1 deselected'
      grep -q test_fast "$f" || continue;;
    test_*.py) ;;
    *) continue;;
  esac
  echo "$f . [100%]"
  passed=$((passed + 1))
done
if [ "$passed" = 0 ]; then echo "$slow in 0.01s"; exit 5; fi
echo "$passed passed${slow:+, $slow} in 0.01s"
""")
        (self.repo / 'bin/pytest').chmod(0o755)
        return 'bin/pytest'

    def test_coverage_related_deselected_file(self):
        code, out = self.check(self.invoice_settings() + ' test_start.py')
        self.assertEqual(code, 3, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)
        self.assertRegex(out, r"test_invoice\.py.*1 .*left out by the project's settings")
        self.assertIn('Related: ran 1 more', out)

    def test_coverage_named_deselected_file(self):
        code, out = self.check(self.invoice_settings() + ' test_cart.py test_invoice.py')
        self.assertEqual(code, 3, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)
        self.assertRegex(out, r"test_invoice\.py.*1 .*left out by the project's settings")
        self.assertIn('2-now.log', self.logs(out))

    def test_coverage_some_tests_deselected(self):
        code, out = self.check(self.invoice_settings(True) + ' test_cart.py test_invoice.py')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('CLEAN'), out)
        self.assertRegex(out, r"Result: .*1 .*left out by the project's settings")

    def test_coverage_empty_named_file(self):
        self.commit(test_empty='', test_cart=self.USER.format(1), m='def one(): return 1')
        code, out = self.check(UNITTEST + ' test_cart.py test_empty.py')
        self.assertEqual(code, 3, out)
        self.assertRegex(out, r"test_empty\.py.*0 .*left out by the project's settings")

    def test_coverage_wrapper_failfast(self):
        self.write('test', UNITTEST + ' -f test_shop.py\n')
        body = 'import m\n' + CASE + '    def test_a(self): self.fail("old")\n    def test_b(self): self.assertTrue(m.ok)\n'
        self.commit(test_shop=body, m='ok = True')
        self.write('m.py', 'ok = False')
        code, out = self.check('--runner', 'unittest', 'sh test')
        self.assertEqual(code, 1, out)
        self.assertIn('NEW FAIL [related]', out)
        self.assertIn('new: test_b (test_shop.T', out)

    def test_coverage_wrapper_reports_an_indirect_caller(self):
        self.write('test', UNITTEST + ' -f test_shop.py\n')
        body = CASE + '    def test_a(self): self.fail("old")\n    def test_b(self): self.assertTrue(__import__("m").ok)\n'
        self.commit(test_shop=body, m='ok = True')
        self.write('m.py', 'ok = False')
        code, out = self.check('--runner', 'unittest', 'sh test')
        self.assertIn('new: test_b (test_shop.T', out)

    def test_coverage_failfast_in_the_same_file(self):
        body = 'import m\n' + CASE + '    def test_a(self): self.fail("old")\n    def test_b(self): self.assertTrue(m.ok)\n'
        self.commit(test_shop=body, m='ok = True')
        self.write('m.py', 'ok = False')
        for flag in ('-f', '--failfast'):
            code, out = self.check(f'{UNITTEST} {flag} test_shop.py')
            self.assertEqual(code, 1, out)
            self.assertIn('new: test_b (test_shop.T', out)

    def test_coverage_requires_a_result_for_that_file(self):
        self.write('tests/test_invoice.py', '')
        file = self.repo / 'tests/test_invoice.py'
        for command, output, covered in (
                ('pytest', 'tests/test_invoice.py::test_total PASSED [100%]', True),
                ('pytest', 'other/tests/test_invoice.py::test_total PASSED [100%]', False),
                ('pytest', 'tests/test_invoice.py ... [ 30%]', True),
                ('pytest -k total', 'tests/test_invoice.py::test_total PASSED [100%]', False),
                (UNITTEST + ' discover -k total', 'test_total (tests.test_invoice.T.test_total) ... ok', False),
                ('make test', '> pytest tests/test_invoice.py', False),
                ('make test', 'test_total (tests.test_invoice.T.test_total) ... ok', True)):
            with self.subTest(command=command, output=output):
                plan = CHECK.Plan(dict(command=command, folder=self.repo), CHECK.read(output, command, 0))
                self.assertEqual(plan.covers(file), covered)

    def test_coverage_bail_keeps_only_finished_files(self):
        for name in ('app', 'old', 'invoice'):
            self.write(name + '.test.js', '')
        command = 'jest --bail app.test.js old.test.js invoice.test.js'
        output = 'PASS app.test.js\nFAIL old.test.js\nTests: 1 failed, 1 passed, 2 total'
        plan = CHECK.Plan(dict(command=command, folder=self.repo), CHECK.read(output, command, 1))
        self.assertTrue(plan.covers(self.repo / 'app.test.js'))
        self.assertFalse(plan.covers(self.repo / 'old.test.js'))
        self.assertFalse(plan.covers(self.repo / 'invoice.test.js'))

    def test_coverage_failfast_without_a_known_caller_is_incomplete(self):
        self.commit(test_shop=ADD.format(True))
        code, out = self.check(UNITTEST + ' -f')
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith('INCOMPLETE'), out)

    def test_coverage_pytest_exitfirst(self):
        self.write('bin/pytest', """#!/bin/sh
case "$*" in
  *-x*|*--maxfail*) echo '____ test_old ____
E   assert False
=== short test summary info ===
FAILED test_old.py::test_old
1 failed in 0.1s'; exit 1;;
esac
shift  # --continue-on-collection-errors
""" + UNITTEST + ' "$@"\n')
        (self.repo / 'bin/pytest').chmod(0o755)
        self.commit(test_old='def test_old(): assert False', test_invoice=self.USER.format(1), m='def one(): return 1')
        self.write('m.py', 'def one(): return 2')
        for flag in ('-x', '--maxfail=1', '--maxfail 1'):
            code, out = self.check(f'bin/pytest {flag} test_old.py test_invoice.py')
            self.assertEqual(code, 1, out)
            self.assertIn('NEW FAIL [related]', out)

    def test_coverage_jest_bail(self):
        self.write('bin/jest', """#!/bin/sh
case "$*" in
  *--bail*) echo 'FAIL old.test.js
  ● old
    Expected: 2
    Received: 1
Tests: 1 failed, 1 total'; exit 1;;
esac
node --test "$@"
""")
        (self.repo / 'bin/jest').chmod(0o755)
        self.write('old.test.js', '')
        self.write('invoice.test.js', "require('node:test')('invoice', () => require('assert').equal(require('./price'), 1))")
        self.write('price.js', 'module.exports = 1')
        self.commit()
        self.write('price.js', 'module.exports = 2')
        code, out = self.check('bin/jest --bail old.test.js invoice.test.js')
        self.assertEqual(code, 1, out)
        self.assertIn('NEW FAIL [related]', out)

    def test_incomplete_is_first_and_the_task_can_be_repeated(self):
        self.two_projects()
        self.check('--task', '1', 'true')
        for _ in range(2):
            code, out = self.check('--all', '--model', 'small')
            self.assertEqual(code, 3, out)
            self.assertTrue(out.startswith('INCOMPLETE'), out)
            self.assertIn('Result: INCOMPLETE', out)
            self.assertFalse((self.repo / '.git/forkwing-models.json').exists())
        self.write('b/y.py', 'V = 1  # fixed\n')
        self.check('--task', '1', f'cd b && {UNITTEST} test_new')
        code, out = self.check('--all')
        self.assertTrue(out.startswith('CLEAN'), out)
        self.assertEqual(code, 0, out)

    def test_related_tests_without_a_known_runner_are_only_named(self):
        code, out = self.related('true', test_b=self.USER.format(1))
        self.assertEqual(code, 3, out)
        self.assertIn('Related, not run (1): test_b.py', out)

    def two_projects(self):
        """A change in b breaks an old test that its agent does not run."""
        self.commit(a__x='V = 1\n', a__test_x=CASE + '    def test_x(self): import x\n',
                    b__y='V = 1\n', b__test_new=CASE + '    def test_new(self): pass\n',
                    b__test_old=CASE + '    def test_old(self):\n        import y\n        self.assertEqual(y.V, 1)\n')
        self.write('b/y.py', 'V = 2\n')

    def test_a_quick_try_does_not_replace_the_last_test_of_a_task(self):
        self.two_projects()
        self.check('--task', '1', f'cd b && {UNITTEST} test_new')
        self.check('--task', '1', f'cd b && {PYTHON} -c "import y"')
        code, out = self.check('--all')
        self.assertIn('NEW FAIL [related]', out)
        self.assertIn('test_old', out)
        self.assertEqual((code, out.count('OK       [1]')), (1, 2), out)

    def test_a_project_without_any_command_is_named_too(self):
        self.two_projects()
        for quick in ([], [f'{PYTHON} -c "print(1)"']):
            code, out = self.check(f'cd a && {UNITTEST} test_x', *quick)
            self.assertNotIn('nothing new fails', out)
            self.assertIn('the changed code in b. Check', out)

    def test_the_main_folder_has_a_name(self):
        code, out = self.related('true', test_b=self.USER.format(1))
        self.assertIn('the changed code in the main folder. Check', out)

    def test_a_linked_folder_is_the_same_folder(self):
        self.two_projects()
        link = self.repo.parent / 'link'
        link.symlink_to(self.repo)
        code, out = self.check(f'cd "{link}/b" && {UNITTEST} test_new')
        # The path leads to the present code, so nothing can say whether the failure is new.
        self.assertIn('unknown whether new (1): test_old', out)
        self.assertNotIn('no known test command', out)

    def test_tests_for_real_services_need_no_other_command(self):
        self.commit(b__y='V = 1\n', b__e2e__test_y='import y\n')
        self.write('b/y.py', 'V = 2\n')
        code, out = self.check('true')
        self.assertEqual(code, 3, out)
        self.assertIn('Result: INCOMPLETE', out)

    def test_the_advice_after_all_is_a_command_that_works(self):
        self.two_projects()
        self.check('--task', '1', f'cd b && {PYTHON} -c "import y"')
        self.assertIn('Check again with a test command for them instead of --all', self.check('--all')[1])

    def test_a_test_that_did_not_pass_is_not_kept_behind_a_quick_try(self):
        self.two_projects()
        self.check('--task', '1', f'cd b && {UNITTEST} test_wrong_name')
        self.check('--task', '1', f'cd b && {PYTHON} -c "import y"')
        code, out = self.check('--all')
        self.assertNotIn('test_wrong_name', out)

    def test_the_result_says_that_old_tests_of_a_project_did_not_run(self):
        self.two_projects()
        code, out = self.check(f'cd a && {UNITTEST} test_x', f'cd b && {PYTHON} -c "import y"')
        self.assertIn('not run (1): b/test_old.py', out)
        self.assertNotIn('nothing new fails', out)
        self.assertIn('no known test command ran the old tests that use the changed code in b. Check again with a test command for them', out)

    def test_a_command_may_change_the_folder_twice(self):
        self.two_projects()
        code, out = self.check(f'cd "{self.repo}" && cd b && {UNITTEST} test_new')
        self.assertIn('NEW FAIL [related]', out)
        self.assertIn('test_old', out)

    def test_every_project_has_its_own_share_of_old_tests(self):
        files = {f'{p}__test_{n}': CASE + '    def test_n(self):\n        import m\n' for p in 'ab' for n in range(3)}
        self.commit(a__m='V = 1\n', b__m='V = 1\n', a__test_z=CASE, b__test_z=CASE, **files)
        self.write('a/m.py', 'V = 2\n')
        self.write('b/m.py', 'V = 2\n')
        checks = [dict(command=f'cd {p} && {UNITTEST} test_z', folder=str(self.repo)) for p in 'ab']
        with patch.object(CHECK, 'MOST', 3):
            more, left, lost = CHECK.related(self.repo, 'HEAD', [('M', 'a/m.py'), ('M', 'b/m.py')], checks)
        self.assertEqual((sum(len(m['files']) for m in more), left, lost), (6, [], []))
        with patch.object(CHECK, 'MOST', 2):
            more, left, lost = CHECK.related(self.repo, 'HEAD', [('M', 'a/m.py'), ('M', 'b/m.py')], checks)
        self.assertEqual((sorted(f[0] for m in more for f in m['files']), lost), (['a', 'a', 'b', 'b'], []))

    def test_a_working_test_command_for_each_project_is_enough(self):
        self.two_projects()
        self.write('b/y.py', 'V = 1  # same\n')
        code, out = self.check(f'cd a && {UNITTEST} test_x', f'cd b && {UNITTEST} test_new')
        self.assertEqual(code, 0, out)
        self.assertIn('Result: nothing new fails', out)

    def test_related_tests_that_cannot_run_here_are_only_named(self):
        code, out = self.related(test_b='import m, os\nos._exit(3)\n')
        self.assertEqual(code, 3, out)
        self.assertIn('Related, not run (1): test_b.py', out)

    def test_tests_that_may_touch_real_services_are_only_named(self):
        code, out = self.related(integration__test_b=self.USER.format(1), test_c=self.USER.format(2))
        self.assertEqual(code, 3, out)
        self.assertIn('Related: ran 1 more', out)
        self.assertIn('Related, not run (1): integration/test_b.py', out)

    def test_end_to_end_tests_are_only_named(self):
        for folder in ('end2end', 'end-to-end', 'end_to_end', 'endtoend', 'e2e', 'benchmarks', 'bench', 'cypress'):
            self.assertTrue(CHECK.APART.search(f'tests/{folder}/test_b.py'), folder)
        for name in ('tests/test_append_to_endpoint.py', 'tests/backends/test_b.py', 'tests/test_workbench.py', 'tests/unit/test_benchmark.py'):
            self.assertFalse(CHECK.APART.search(name), name)
        code, out = self.related(end2end__test_b=self.USER.format(1), test_c=self.USER.format(2))
        self.assertEqual(code, 3, out)
        self.assertIn('Related, not run (1): end2end/test_b.py', out)

    def test_finish_many_related_files_with_the_printed_command(self):
        self.related('--task', 'shop', UNITTEST + ' test_a',
                     **{f'test_{i:02}': self.USER.format(2) for i in range(47)})
        for args, count in [(('--all',), 7), (('--related-seconds', '0', '--', UNITTEST + ' test_a'), 47)]:
            with self.subTest(args=args):
                code, out = self.check('--serial', '--allow', 'm.py', *args)
                self.assertEqual(code, 3, out)
                self.assertIn(f'{count} related files unfinished', out)
                command = next((s for s in out.splitlines() if '--full-related' in s), '')
                self.assertIn('--allow m.py', command, out)
                done = subprocess.run(shlex.split(command), cwd=self.repo, env=dict(os.environ, TMPDIR=str(self.tmp)),
                                      capture_output=True, text=True, timeout=30)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn('Related: ran 47 more', done.stdout)

    def test_retry_keeps_env_values_out_of_the_report(self):
        body = self.USER.replace('m.one(), {}', '__import__("os").environ["FLAG"], "private value"')
        code, out = self.related('--related-seconds', '0', '--env', 'FLAG', 'private value',
                                 '--', UNITTEST + ' test_a', test_b=body)
        self.assertEqual(code, 3, out)
        self.assertNotIn('private value', out)
        command = out.split('To run all eligible related tests:\n')[1].splitlines()[0]
        done = subprocess.run(shlex.split(command), cwd=self.repo, env=dict(os.environ, TMPDIR=str(self.tmp)),
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('Related: ran 1 more', done.stdout)

    def test_base_timeout_lists_unfinished_files(self):
        self.commit(m='V = 1\n', test_a=CASE + '    def test_a(self): pass\n',
                    test_b=CASE + '    def test_b(self):\n        import m, time\n'
                                  '        if m.V == 1: time.sleep(8)\n        self.fail()\n')
        self.write('m.py', 'V = 2\n')
        code, out = self.check('--related-seconds', '2', UNITTEST + ' test_a')
        self.assertEqual(code, 1, out)
        self.assertIn('UNKNOWN', out)
        self.assertIn('not finished in time (1): test_b.py', out)
        self.assertIn('--full-related', out)

    def test_late_batches_stay_out(self):
        self.commit(m='def total(): return 1\n', test_main=CASE + '    def test_a(self): pass\n',
                    **{f'test_{i:02}': 'import m\n' for i in range(12)})
        self.write('m.py', 'def total(): return 2\n')
        calls = []
        clock = 0

        def run(command, *args):
            nonlocal clock
            calls.append(command)
            if len(calls) == 2:
                clock = 1
            else:
                return dict(CHECK.read('test_main.py . [100%]\n1 passed in 0.1s', command), status=0, links=[])
            return dict(status=0, failed={}, seen=True, ran=1, links=[], unnamed=0)

        here, out = os.getcwd(), io.StringIO()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, here)
        with patch.object(CHECK, 'RELATED', .1), patch.object(CHECK, 'stopping', threading.Event()), \
                patch.object(CHECK, 'time', monotonic=lambda: clock, time=time.time), \
                patch.object(CHECK, 'run', run), contextlib.redirect_stdout(out), \
                patch.object(sys, 'argv', ['check.py', '--serial', 'pytest test_main.py']):
            self.assertEqual(CHECK.main(), 3)
        self.assertEqual(len(calls), 2)
        self.assertIn('test_00.py', calls[1])
        self.assertIn('test_11.py', out.getvalue())
        self.assertIn('not finished in time (12)', out.getvalue())

    def test_related_batch_without_failure_data_stays_open(self):
        self.commit(m='ok = True', test_main='', test_cart='import m')
        self.write('m.py', 'ok = False')
        here, out = os.getcwd(), io.StringIO()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, here)
        main = dict(CHECK.read('test_main.py . [100%]\n1 passed in 0.1s', 'pytest'), status=0, links=[])
        cart = dict(status=0, seen=True, ran=1, links=[], reported={'test_cart.py'}, broken={'test_cart.py'})
        with patch.object(CHECK, 'stopping', threading.Event()), patch.object(CHECK, 'run', side_effect=[main, cart]), \
                contextlib.redirect_stdout(out), patch.object(sys, 'argv', ['check.py', 'pytest test_main.py']):
            self.assertEqual(CHECK.main(), 3, out.getvalue())
        self.assertIn('Related, not run (1): test_cart.py', out.getvalue())

    def test_a_group_that_waited_is_compared_in_the_same_time(self):
        """Both versions need longer than what is left, so nothing is new."""
        slow = CASE + '    def test_a(self):\n        import m, time\n        time.sleep({})\n'
        with patch.object(CHECK, 'RELATED', 6), patch.object(CHECK, 'stopping', threading.Event()), \
                patch.object(sys, 'argv', ['check.py', '--serial', f'{UNITTEST} test_a']):
            self.commit(m='def one():\n    return 1\n', test_a=CASE + '    def test_a(self): pass\n', test_b0=slow.format(.6),
                        **{f'test_b{n}': self.USER.format('m.one()') for n in range(1, 5)}, test_z=slow.format(5.6))
            self.write('m.py', 'def one():\n    return 2\n')
            here, out = os.getcwd(), io.StringIO()
            os.chdir(self.repo)
            self.addCleanup(os.chdir, here)
            with contextlib.redirect_stdout(out):
                self.assertEqual(CHECK.main(), 3, out.getvalue())
        self.assertIn('Related, not finished in time (1): test_z.py', out.getvalue())

    def test_a_slow_file_does_not_hide_the_others(self):
        slow = CASE + '    def test_a(self):\n        import m, time\n        time.sleep(30)\n'
        with patch.object(CHECK, 'RELATED', 5), patch.object(CHECK, 'stopping', threading.Event()), patch.object(sys, 'argv', ['check.py', f'{UNITTEST} test_a']):
            self.commit(m='def one():\n    return 1\n', test_a=CASE + '    def test_a(self): pass\n',
                        **{f'test_b{n}': self.USER.format(1 if n == 6 else 2) for n in range(7)}, test_z=slow)
            self.write('m.py', 'def one():\n    return 2\n')
            here, out = os.getcwd(), io.StringIO()
            os.chdir(self.repo)
            self.addCleanup(os.chdir, here)
            with contextlib.redirect_stdout(out):
                CHECK.main()
        self.assertIn('ran 5 more', out.getvalue())
        self.assertIn('Related, not finished in time (3): test_b5.py', out.getvalue())

    def test_projects_in_one_repository_stay_apart(self):
        files = {f'{p}/{n}': text for p in 'ab' for n, text in {
            'm.py': 'def one():\n    return 1\n', 'test_a.py': CASE + '    def test_a(self): pass\n', 'test_b.py': self.USER.format(1)}.items()}
        self.commit()
        for name, text in files.items():
            self.write(name, text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Two')
        self.write('a/m.py', 'def one():\n    return 2\n')
        code, out = self.check(f'cd a && {UNITTEST} test_a', f'cd b && {UNITTEST} test_a')
        self.assertEqual(code, 1, out)
        self.assertIn('Related: ran 1 more', out)
        self.assertRegex(out, r'NEW FAIL \[related\] cd a ')

    def test_related_command_keeps_the_runner_and_drops_paths_and_filters(self):
        self.commit()
        for name in ('a/tests/test_x.py', 'a/tests/test_y.py', 'a/src/x.test.ts', 'a/src/y.test.ts'):
            self.write(name, '')
        for command, wanted in {
                'cd a && X="$HOME/x" python3 -m pytest -q -p no:x tests/test_x.py 2>&1 | tail -5':
                    'cd a && X="$HOME/x" python3 -m pytest --continue-on-collection-errors -q -p no:x tests/test_y.py',
                'cd a && pytest tests/test_x.py::test_b -k "b or c" -x': 'cd a && pytest --continue-on-collection-errors tests/test_y.py',
                'cd a && python3 -m unittest -v tests.test_x.T': 'cd a && python3 -m unittest -v tests/test_y.py',
                'cd a; python3 -m unittest discover -s tests -p "test_x*"': 'cd a; python3 -m unittest tests/test_y.py',
                'cd a && . env/activate && pytest --cov src tests/test_x.py': 'cd a && . env/activate && pytest --continue-on-collection-errors tests/test_y.py',
                'cd a && npx vitest run src/x.test.ts': 'cd a && npx vitest run src/y.test.ts',
                'cd a && npx jest src/x.test.ts -t adds': 'cd a && npx jest src/y.test.ts',
                'cd a && node --test --import tsx src/x.test.ts': 'cd a && node --test --import tsx src/y.test.ts',
        }.items():
            with self.subTest(command):
                plan = CHECK.Plan(dict(command=command, folder=str(self.repo)))
                name = 'a/tests/test_y.py' if 'py' in command else 'a/src/y.test.ts'
                self.assertFalse(plan.covers(self.repo / name))
                self.assertEqual(plan.swap([self.repo / name]), wanted)
                self.assertTrue(plan.runs(self.repo / name, []))
        for more in ('--junitxml report.xml', '--junit-xml r.xml', '-q &> out.log', '-q > out.log', '-q # quick', '--maxfail $(echo 3)', '--unknown', '--unknown=1',
                     "-m 'not aws'", '--ignore tests/aws', "-k 'not slow'"):
            plan = CHECK.Plan(dict(command=f'cd a && pytest tests/test_x.py {more}', folder=str(self.repo)))
            self.assertFalse(plan.runs(self.repo / 'a/tests/test_y.py', []), more)
        for command in ('npm test -- src/x.test.ts', 'npx jest src/x.test.ts --outputFile out.json', 'node --test src/x.test.ts --test-reporter-destination out.tap',
                        'node --test --env-file .env src/x.test.ts', 'uv run --with pytest npx jest src/x.test.ts', 'npm run test:e2e -- src/x.test.ts',
                        'node --test --experimental-loader ./loader.mjs src/x.test.ts'):
            plan = CHECK.Plan(dict(command=f'cd a && {command}', folder=str(self.repo)))
            self.assertFalse(plan.runs(self.repo / 'a/src/y.test.ts', []), command)
        self.write('a/tests/test_z.py', 'pytestmark = pytest.mark.integration')
        self.write('a/tests/Integration/test_y.py', '')
        plan = CHECK.Plan(dict(command='cd a && pytest tests/test_x.py', folder=str(self.repo)))
        for name in ('test_z.py', 'Integration/test_y.py'):
            self.assertFalse(plan.runs(self.repo / 'a/tests' / name, []), name)
        self.write('a/tests/e2e/test_e.py', '')
        plan = CHECK.Plan(dict(command='cd a && pytest tests/Integration/test_y.py', folder=str(self.repo)))
        self.assertFalse(plan.runs(self.repo / 'a/tests/e2e/test_e.py', []))
        self.write('a/tests/test_smoke.py', '')
        plan = CHECK.Plan(dict(command='cd a && pytest tests/test_smoke.py', folder=str(self.repo)))
        self.assertFalse(plan.runs(self.repo / 'a/tests/e2e/test_e.py', []))
        self.assertFalse(CHECK.Plan(dict(command='python3 -m pytest', folder=str(self.repo))).covers(self.repo / 'a/src/x.test.ts'))
        plan = CHECK.Plan(dict(command='cd a && npx jest --color src/x.test.ts', folder=str(self.repo)))
        self.assertFalse(plan.covers(self.repo / 'a/src/x.test.ts'))
        plan = CHECK.Plan(dict(command='cd a && npx vitest run src/x.test.ts', folder=str(self.repo)))
        self.assertFalse(plan.runs(self.repo / 'a/src/y.test.ts', ['a/e2e/src/y.test.ts']))  # the path is a pattern
        for command in ('cd a && pytest tests', 'cd a && npm test', 'pytest', 'cd a && npx jest src', 'python3 -m unittest discover',
                        'python3 -m unittest discover -s a/tests -v', 'cd a && jest --color src'):
            plan = CHECK.Plan(dict(command=command, folder=str(self.repo)))
            self.assertFalse(plan.covers(self.repo / ('a/src/y.test.ts' if re.search('jest|npm', command) else 'a/tests/test_y.py')), command)
        for command in ('make test', 'ls .', 'export X=1 && cd a && pytest', 'sh run.sh', 'pytest a/tests/test_x.py; true', 'python3 -c "import pytest"', 'pytest a/tests/gone_test.py',
                        'python3 -m unittest discover -s a/tests -k test_a', 'ruff check .', 'python3 -m compileall a/tests', 'make -C web test',
                        'uv run --directory b python3 -m pytest', "bash -c 'cd web && make test'", 'pytest --unknown=1', 'cd a && pytest tests; true',
                        "PYTEST_ADDOPTS='-k test_a' python3 -m pytest", 'npx jest'):
            plan = CHECK.Plan(dict(command=command, folder=str(self.repo)))
            self.assertFalse(plan.covers(self.repo / 'a/tests/test_y.py'), command)

    def test_a_report_file_never_replaces_another_test(self):
        self.commit(m='', test_a='import m\ndef test_a(): pass\n', test_b='import m\ndef test_b(): assert 0\n')
        self.write('m.py', 'x = 1\n')
        self.write('bin/pytest', 'for last; do :; done; echo report > "$last"; echo "1 passed in 0.1s"\n')
        (self.repo / 'bin/pytest').chmod(0o755)
        _, out = self.check('bin/pytest test_a.py --junitxml report.xml')
        self.assertTrue((self.repo / 'report.xml').exists())
        self.assertRegex(out, r'Related, not run .*test_b.py')
        self.assertEqual((self.repo / 'test_b.py').read_text(), 'import m\ndef test_b(): assert 0\n')

    def test_a_related_test_that_hangs_now_is_not_hidden(self):
        slow = CASE + '    def test_a(self):\n        import m, time\n        time.sleep(0 if m.one() == 1 else 60)\n'
        with patch.object(CHECK, 'RELATED', 4), patch.object(CHECK, 'stopping', threading.Event()), patch.object(sys, 'argv', ['check.py', f'{UNITTEST} test_a']):
            self.commit(m='def one():\n    return 1\n', test_a=CASE + '    def test_a(self): pass\n', test_b=slow)
            self.write('m.py', 'def one():\n    return 2\n')
            here, out = os.getcwd(), io.StringIO()
            os.chdir(self.repo)
            self.addCleanup(os.chdir, here)
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as end:
                sys.exit(CHECK.main())
        self.assertIn('but the old code did', out.getvalue())
        self.assertEqual(end.exception.code, 1)

    def test_a_crash_after_an_old_failure_is_not_fine(self):
        code, out = self.related(test_b=CASE + '    def test_a(self):\n        import m, os\n        os._exit(3) if m.one() == 2 else self.fail()\n')
        self.assertNotIn('nothing new fails. ', out)
        self.assertEqual(code, 1, out)

    def test_a_test_that_reads_tags_is_compared_with_the_same_tags(self):
        body = '    def test_a(self):\n        import subprocess, m\n        self.assertEqual(subprocess.check_output(["git", "tag"], text=True)[:-1] * m.one(), "v1")\n'
        self.commit(m='def one():\n    return 1\n', test_a=CASE + body)
        self.git('tag', 'v1')
        self.git('update-ref', 'refs/notes/caf\u00e9', 'HEAD')
        self.write('m.py', 'def one():\n    return 0\n')
        code, out = self.check(f'{UNITTEST} test_a')
        self.assertIn('NEW FAIL', out)

    def test_a_test_that_reads_the_remote_is_compared_with_the_same_remote(self):
        body = '    def test_a(self):\n        import subprocess, m\n        self.assertEqual(subprocess.check_output(["git", "config", "remote.origin.url"], text=True)[:-1] * m.one(), "x:y")\n'
        self.commit(m='def one():\n    return 1\n', test_a=CASE + body)
        self.git('remote', 'add', 'origin', 'x:y')
        self.write('m.py', 'def one():\n    return 0\n')
        with patch.dict(os.environ, LC_ALL='C'):
            code, out = self.check(f'{UNITTEST} test_a')
        self.assertIn('NEW FAIL', out)

    def test_an_old_failure_that_stops_the_related_run_is_not_fine(self):
        body = '    def test_a(self):\n        import m\n        self.fail(m.one())\n    def test_b(self):\n        import m\n        self.assertEqual(m.one(), 1)\n'
        code, out = self.related(f'{UNITTEST} -f test_a', test_b=CASE + body)
        self.assertEqual(code, 1, out)

    def test_an_index_file_and_a_search_with_submodules_are_found(self):
        self.commit()
        self.git('config', 'submodule.recurse', 'true')
        self.write('src/index.js', '1')
        self.write('src/a.test.js', "const x = require('./index')")
        self.assertEqual(CHECK.affected(self.repo, '.', 'HEAD', [('M', 'src/index.js')]), ['src/a.test.js'])

    def test_many_changed_files_do_not_slow_the_search(self):
        keys = {f'project-{n:02}/lib/part{n % 40}/module_{n}' for n in range(5_000)}
        text = '\n'.join(f'from other.package{n} import name_{n}' for n in range(2_000))
        ends = CHECK.endings(keys)
        start = time.monotonic()
        self.assertFalse(CHECK.uses('t/test_a.py', text, keys, ends))
        self.assertTrue(CHECK.uses('t/test_a.py', text + '\nfrom lib.part3 import module_43', keys, ends))
        self.assertLess(time.monotonic() - start, 1)

    def test_alone_compares_one_command_and_runs_no_related_tests(self):
        self.write('m.py', 'def one(): return 1\n')
        body = '    def test_a(self):\n        import m\n        self.fail()\n'
        self.commit(test_a=CASE + body, test_b=CASE + body)
        self.write('m.py', 'def one(): return 2\n')
        code, out = self.check('--alone', f'{UNITTEST} test_a')
        self.assertEqual(code, 0, out)
        self.assertIn('OLD FAIL', out)
        self.assertIn('no search for related tests', out)
        self.assertNotIn('Related', out)
        self.assertIn('Related', self.check(f'{UNITTEST} test_a')[1])
        self.assertEqual(self.check('--alone', '--all')[0], 2)

    def test_a_stop_during_the_cleanup_leaves_nothing(self):
        self.commit(test_a=CASE + '    def test_a(self): self.fail()\n')
        tools = self.repo.parent / 'tools'
        tools.mkdir()
        (tools / 'rm').write_text(f'#!/bin/sh\ntouch "{tools}/started"; sleep 2\nexec {shutil.which("rm")} "$@"\n')
        (tools / 'rm').chmod(0o755)
        process = subprocess.Popen([sys.executable, str(SCRIPT), f'{UNITTEST} test_a'], cwd=self.repo,
                                   env=dict(os.environ, TMPDIR=str(self.tmp), PATH=f'{tools}:{os.environ["PATH"]}'),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        end = time.monotonic() + 20
        while not (tools / 'started').exists() and time.monotonic() < end:
            time.sleep(.05)
        self.assertTrue((tools / 'started').exists())
        process.send_signal(signal.SIGINT)
        time.sleep(.1)
        process.send_signal(signal.SIGINT)  # some programs send it twice
        self.assertEqual(process.wait(20), 128 + signal.SIGINT)
        self.assertEqual({p.name for p in self.tmp.glob('fw-check-*/*')}, {'logs'})

    def test_a_second_stop_ends_a_stuck_cleanup(self):
        self.commit(test_a=CASE + '    def test_a(self): self.fail()\n')
        tools = self.repo.parent / 'tools'
        tools.mkdir()
        (tools / 'rm').write_text(f'#!/bin/sh\ntrap "" INT; touch "{tools}/started"; exec sleep 40\n')
        (tools / 'rm').chmod(0o755)
        process = subprocess.Popen([sys.executable, str(SCRIPT), f'{UNITTEST} test_a'], cwd=self.repo, start_new_session=True,
                                   env=dict(os.environ, TMPDIR=str(self.tmp), PATH=f'{tools}:{os.environ["PATH"]}'),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        end = time.monotonic() + 20
        while not (tools / 'started').exists() and time.monotonic() < end:
            time.sleep(.05)
        for _ in range(2):  # as Ctrl-C in a terminal does, for the whole group
            self.assertIsNone(process.poll())
            os.killpg(process.pid, signal.SIGINT)
            time.sleep(1)
        self.assertEqual(process.wait(10), 128 + signal.SIGINT)
        os.killpg(process.pid, signal.SIGKILL)  # the program that was stuck

    def test_both_runs_have_temporary_folders_of_the_same_length(self):
        self.commit(test_a=CASE + '    def test_a(self):\n        import os\n        self.fail(len(os.environ["TMPDIR"]))\n')
        code, out = self.check(f'{UNITTEST} test_a')
        self.assertEqual(code, 0, out)
        self.assertIn('OLD FAIL', out)

    def test_an_error_that_was_not_read_comes_with_advice(self):
        self.commit()
        command = self.output('=== short test summary info ===\nFAILED t/test_x.py::test_a\n==== 1 failed in 0.02s ====\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'Report')
        code, out = self.check('--', command)
        self.assertEqual(code, 1, out)
        self.assertIn('its error was not read', out)
        self.assertIn('use --tb=short', out)

    def test_colors_in_the_git_settings_do_not_hide_related_tests(self):
        self.git('init', '-q')
        for part in ('ui', 'grep', 'diff'):
            self.git('config', f'color.{part}', 'always')
        code, out = self.related(test_b=self.USER.format(1))
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r'NEW FAIL \[related\]')

    def test_the_search_finds_the_same_files_without_perl_patterns(self):
        for name in ('m', 'a-b', 'm.x', 'été'):
            self.write(f'src/{name}.js', 'x')
        self.write('src/one.test.js', "require('./m')")
        self.write('src/two.test.js', "require('./a-b')")
        self.write('src/three.test.js', "require('./m.x')")
        self.write('src/four.test.js', "require('./été')")
        self.write('src/five.test.js', "require('./mm'); m_ = 1")
        self.commit()
        paths = [f'src/{n}.js' for n in ('m', 'a-b', 'm.x', 'été')]
        fast = CHECK.users(self.repo, '.', paths)
        self.assertEqual(sorted(fast), [f'src/{n}.test.js' for n in ('four', 'one', 'three', 'two')])
        many = paths + [f'src/n{i}.js' for i in range(1200)]
        self.assertEqual(CHECK.users(self.repo, '.', many), fast)
        tools = self.slow_git('-lzP', 'exit 128')
        with patch.dict(os.environ, PATH=f'{tools}:{os.environ["PATH"]}'):
            self.assertEqual(CHECK.users(self.repo, '.', paths), fast)
        self.assertTrue((tools / 'started').exists())

    def test_the_copy_is_deleted_but_nothing_outside(self):
        self.write('keep/file.txt', 'x')
        copy = self.repo / 'copy'
        for name in ('a/b/c.txt', 'a/-rf', 'with space/d.txt', 'locked/e.txt', 'top.txt'):
            self.write(f'copy/{name}', 'x')
        (copy / 'link').symlink_to(self.repo / 'keep')
        (copy / 'a/link').symlink_to(self.repo / 'keep')
        (copy / 'locked').chmod(0)
        CHECK.remove(copy)
        if copy.exists():  # only the locked folder may stay
            self.assertEqual([p.name for p in copy.iterdir()], ['locked'])
            (copy / 'locked').chmod(0o700)
        self.assertTrue((self.repo / 'keep/file.txt').is_file())

    def test_a_replaced_or_locked_copy_does_no_harm(self):
        self.write('keep/sub/file.txt', 'x')
        copy = self.repo / 'copy'
        copy.symlink_to(self.repo / 'keep')
        CHECK.remove(copy)
        self.assertFalse(copy.is_symlink())
        self.assertTrue((self.repo / 'keep/sub/file.txt').is_file())
        self.commit(test_a='import os, unittest\nif "fw-check-" in os.getcwd(): os.chmod(".", 0)\n'
                    'class T(unittest.TestCase):\n    def test_a(self): self.fail()\n')
        out = self.check(f'{UNITTEST} test_a')[1]
        for locked in self.tmp.glob('fw-check-*/base'):
            locked.chmod(0o700)
        self.assertIn('Result:', out)
        # Locking the copy can hide the source line in unittest's traceback.
        # The checker may quote both reports, but must never crash itself.
        self.assertNotRegex(out, r'(?m)^Traceback')
        self.assertNotIn('check.py", line', out)
        self.assertNotIn('NEW FAIL', out)

    def slow_git(self, words, wait):
        """A PATH whose git first runs something else for the commands with these words."""
        tools = self.repo.parent / 'tools'
        tools.mkdir(exist_ok=True)
        (tools / 'git').write_text(f'#!/bin/sh\ncase "$*" in *"{words}"*) touch "{tools}/started"; {wait};; esac\n'
                                   f'exec {shutil.which("git")} "$@"\n')
        (tools / 'git').chmod(0o755)
        return tools

    def test_a_stop_during_the_copy_or_the_search_is_quick_and_leaves_nothing(self):
        self.write('m.py', 'def one(): return 1\n')
        self.commit(test_a=CASE + '    def test_a(self):\n        import m\n        self.fail()\n')
        self.write('m.py', 'def one(): return 2\n')
        for words in (' checkout-index ', ' grep '):
            with self.subTest(words):
                tools = self.slow_git(words, 'exec sleep 40')
                (tools / 'started').unlink() if (tools / 'started').exists() else None
                process = subprocess.Popen([sys.executable, str(SCRIPT), f'{UNITTEST} test_a'], cwd=self.repo,
                                           env=dict(os.environ, TMPDIR=str(self.tmp), PATH=f'{tools}:{os.environ["PATH"]}'),
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.addCleanup(process.kill)
                end = time.monotonic() + 20
                while not (tools / 'started').exists() and time.monotonic() < end:
                    time.sleep(.05)
                process.send_signal(signal.SIGTERM)
                self.assertEqual(process.wait(10), 128 + signal.SIGTERM)
                self.assertEqual({p.name for p in self.tmp.glob('fw-check-*/*')}, {'logs'})

    def test_a_temporary_folder_in_the_project_is_not_searched(self):
        self.tmp = self.repo / 'scratch'
        self.tmp.mkdir()
        self.write('m.py', 'def one(): return 1\n')
        body = '    def test_a(self):\n        import m\n        self.assertEqual(m.one(), 1)\n'
        self.commit(test_a=CASE + '    def test_a(self): self.fail()\n', test_b=CASE + body)
        self.write('m.py', 'def one(): return 2\n')
        tools = self.slow_git('ls-files -z --cached', 'sleep 2')
        with patch.dict(os.environ, PATH=f'{tools}:{os.environ["PATH"]}'):
            code, out = self.check(f'{UNITTEST} test_a')
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r'NEW FAIL \[related\].*test_b')
        self.assertNotRegex(out, r'fw-check-\w+/base')

    def test_long_words_and_blank_lines_are_read_quickly(self):
        start = time.monotonic()
        CHECK.uses('a.py', 'a' * 300_000 + '\n' * 50_000 + '/' * 50_000 + ' ' + '.a' * 50_000, {'m'}, set())
        self.assertLess(time.monotonic() - start, 3)

    def test_the_real_repository_keeps_its_settings_when_a_hook_sets_git_dir(self):
        self.commit(test_a=CASE + '    def test_a(self): self.fail()\n')
        self.git('worktree', 'add', '-q', '--detach', str(self.repo.parent / 'linked'))
        linked = self.repo.parent / 'linked'
        config = (self.repo / '.git/config').read_text()
        place = subprocess.check_output(['git', 'rev-parse', '--absolute-git-dir'], cwd=linked, text=True).strip()
        with patch.dict(os.environ, GIT_DIR=place, GIT_WORK_TREE=str(linked)):
            code, out = self.check(f'{UNITTEST} test_a', cwd=linked)
        self.assertEqual(code, 0, out)
        self.assertIn('OLD FAIL', out)
        self.assertEqual((self.repo / '.git/config').read_text(), config)
        head = next(self.tmp.glob('fw-check-*/logs')).parent
        self.assertFalse((head / 'base').exists())

    def test_uses_of_a_file_are_read_from_imports_and_strings(self):
        for path, text, target, wanted in (
                ('t/test_a.py', 'from lib.core import (one,\n    basic)', 'lib/core/basic.py', True),
                ('t/test_a.py', 'from lib.core import (one,\n    basic)', 'lib/other/basic.py', False),
                ('t/test_a.py', "patch('lib.core.basic.Name')", 'src/lib/core/basic.py', True),
                ('t/test_a.py', "open('core/basic.py')", 'lib/core/basic.py', True),
                ('t/test_a.py', 'from ..core.basic import x', 'core/basic.py', True),
                ('t/test_a.py', 'import lib.core', 'lib/core/__init__.py', True),
                ('t/test_a.py', 'x = "basic"', 'lib/core/basic.py', False),
                ('src/a.test.ts', "import { x } from './b.js'", 'src/b.ts', True),
                ('src/t/a.test.ts', "vi.mock('../b')", 'src/b/index.ts', True),
                ('src/a.test.ts', "import x from '@/c/b'", 'src/c/b.ts', True),
                ('src/a.test.ts', "import x from './b'", 'lib/b.ts', False)):
            with self.subTest(text + target):
                keys = {CHECK.key(target)}
                self.assertEqual(CHECK.uses(path, text, keys, CHECK.endings(keys)), wanted)


if __name__ == '__main__':
    unittest.main()

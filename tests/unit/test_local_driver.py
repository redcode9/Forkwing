from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from bench import local_driver as driver

SOURCE = """def price(x):
    return str(x)


def tax(x):
    return x * 2
"""
OLD = """import unittest
from shop import tax

class TestShop(unittest.TestCase):
    def test_tax(self):
        self.id = 1
        self.assertEqual(tax(4), 8)
    def test_other(self):
        self.assertEqual(tax(8), 16)
"""
TEST = "from shop import price\nassert price(4) == '4.00'"
CHECKS = dict(p1=TEST)
FIX = dict(target='shop.py:price', code="def price(x):\n    return '%.2f' % x")


def response(reply):
    return dict(choices=[dict(finish_reason='stop', message=dict(content=json.dumps(reply)))])


class Chat(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append((self.path, body))
        answer = self.server.answers.pop(0)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(response(answer)).encode())


class LocalDriver(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'project'
        self.root.mkdir()
        self.path = self.root / 'shop.py'
        self.path.write_text(SOURCE)
        (self.root / 'test_shop.py').write_text(OLD)
        self.sent = []

    def solve(self, replies, **options):
        def send(body):
            self.sent.append(body)
            return response(replies[len(self.sent) - 1])
        return driver.solve(self.root, 'Show two decimal places.', send, calls=len(replies), **options)

    def server(self, answers):
        server = HTTPServer(('127.0.0.1', 0), Chat)
        server.requests = []
        server.answers = answers
        thread = threading.Thread(target=server.serve_forever, args=(.01,))
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return server, 'http://127.0.0.1:%s/v1' % server.server_port

    def test_single_command(self):
        server, url = self.server([CHECKS, FIX])
        cmd = [sys.executable, '-I', driver.__file__, '--trust-code', '--url', url, '--model', 'test',
               '--without', 'sample', 'Two decimals please']
        out = subprocess.check_output(cmd, cwd=self.root, timeout=6, text=True)
        self.assertIn('Changed shop.py', out)
        self.assertIn('Passed p1', out)
        self.assertEqual(server.requests[0][1]['model'], 'test')

    def test_chat_through_http_then_smaller_of_two_green_edits(self):
        server, url = self.server([CHECKS, dict(FIX, code=FIX['code'].replace('return', 'y = 1\n    return')), FIX])
        result = driver.solve(self.root, 'Use two decimals', lambda b: driver.request(url, b, 5), calls=3)
        self.assertTrue(result['complete'])
        self.assertEqual(result['changed'], ['shop.py'])
        self.assertEqual(self.path.read_text(), SOURCE.replace('return str(x)', "return '%.2f' % x"))
        for index, (path, body) in enumerate(server.requests):
            self.assertEqual(path, '/v1/chat/completions')
            self.assertTrue(body['cache_prompt'])
            self.assertFalse(body['chat_template_kwargs']['enable_thinking'])
            schema = body['response_format']['json_schema']
            self.assertTrue(schema['strict'])
            self.assertFalse(schema['schema']['additionalProperties'])
            self.assertEqual(schema['schema']['required'], ['target', 'code'] if index else ['p1'])
            self.assertEqual(len(body['messages']), 1)
        self.assertFalse(server.answers)

    def test_isolation_first_regression_syntax_retry_and_restart(self):
        bad = dict(target='shop.py', code=FIX['code'] + '\ndef tax(x): return 0')
        answers = [CHECKS, bad, dict(FIX, code='def price('), FIX]
        r = self.solve(answers)
        self.assertTrue(r['complete'])
        self.assertIn('p1: AssertionError at line 2', self.sent[1]['messages'][0]['content'])
        self.assertIn('restart', [item[2] for item in r['attempts']])
        report = self.sent[2]['messages'][0]['content'].split('First failure: ')[1].splitlines()[0]
        self.assertIn('test_other', report)
        self.assertNotIn('test_tax', report)
        self.assertNotIn('First failure', self.sent[3]['messages'][0]['content'])
        self.assertIn('return x * 2', self.path.read_text())

    def test_partial_saved_beside_project(self):
        (self.root / 'rules.md').write_text('- Show two decimals\n- Triple tax')
        checks = dict(CHECKS, p2='from shop import tax\nassert tax(2)==6')
        original = driver.snapshot(self.root)
        r = self.solve([checks, FIX, dict(FIX, target='../escape.py'), dict(FIX, code='bad:')])
        self.assertFalse(r['complete'])
        self.assertIn('p1', r['passed'])
        self.assertEqual(['p2'], r['missing'])
        self.assertEqual(original, driver.snapshot(self.root))
        saved = Path(r['saved'])
        self.assertEqual(saved.parent.resolve(), self.root.parent.resolve())
        self.assertEqual(json.loads(saved.read_text()), {'shop.py': SOURCE.replace('return str(x)', "return '%.2f' % x")})
        self.assertIn('Now shop.py', self.sent[2]['messages'][0]['content'])

    def test_wrong_probe_saves_smallest_safe_edit_even_when_score_never_improves(self):
        wrong = dict(p1=TEST.replace('4.00', 'wrong'))
        larger = dict(FIX, code=FIX['code'].replace('return', 'y = 1\n    return'))
        regression = dict(target='shop.py', code="def price(x): return 'wrong'\ndef tax(x): return 0")
        r = self.solve([wrong, larger, FIX, regression])
        self.assertFalse(r['complete'])
        self.assertEqual(r['changed'], [])
        self.assertEqual(self.path.read_text(), SOURCE)
        self.assertEqual(r['missing'], ['p1'])
        self.assertEqual(json.loads(Path(r['saved']).read_text())['shop.py'],
                         SOURCE.replace('return str(x)', "return '%.2f' % x"))
        self.sent.clear()
        self.assertIsNone(self.solve([wrong, regression])['saved'])

    def test_command_reports_unproven_file_and_leaves_project_untouched(self):
        replies = [response(CHECKS), response(dict(FIX, code="def price(x): return '4'")), TimeoutError()]
        with patch.object(driver.sys, 'argv', ['driver', '--trust-code', 'fix']), \
                patch.object(Path, 'cwd', return_value=self.root), patch('builtins.print') as report, \
                patch.object(driver, 'request', side_effect=replies):
            self.assertEqual(driver.main(), 1)
        saved, = self.root.parent.glob('not-proven-*.json')
        report.assert_any_call('not proven. Saved candidate in', str(saved.resolve()))
        self.assertEqual(self.path.read_text(), SOURCE)

    def test_fresh_script_does_not_change_tests_or_project(self):
        check = TEST.replace('assert', 'open("test_shop.py","w").close()\nassert')
        r = self.solve([dict(p1=check), dict(FIX, target='test_shop.py')])
        self.assertEqual(r['missing'], ['p1'])
        self.assertEqual((self.root / 'test_shop.py').read_text(), OLD)

    def test_invalid_checks_never_count_and_valid_retry_is_possible(self):
        with self.assertRaises(ValueError):
            self.solve([dict(p1='assert True')])
        self.sent.clear()
        with self.assertRaisesRegex(ValueError, 'no check'):
            self.solve([dict(p1='assert 1 == 1')])
        self.sent.clear()
        result = self.solve([{}, CHECKS, FIX])
        self.assertTrue(result['complete'])
        self.assertEqual(result['attempts'][0][0], 'checks')

    def test_refuses_remote_redirects_unlisted_paths_and_truncation(self):
        for url in ('https://127.0.0.1', 'http://127.0.0.1.example.org', 'http://x@localhost', 'http://10.1.1.2'):
            with self.assertRaises(ValueError):
                driver.request(url, {}, 1)
        with patch.object(driver.http.client, 'HTTPConnection') as conn:
            conn.return_value.getresponse.return_value.status = 302
            with self.assertRaises(OSError):
                driver.request('http://127.0.0.1/v1', {}, 1)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            driver.ask(lambda b: {'choices': [{'finish_reason': 'length'}]}, '', {}, 10, None)
        with self.assertRaises(ValueError):
            driver.ask(lambda b: response({'path': '/bad'}), '', {'path': {'enum': ['shop.py']}}, 1, None)

    def test_current_changes_and_links_are_protected(self):
        base = driver.snapshot(self.root)
        self.path.write_text('# new work')
        with self.assertRaisesRegex(ValueError, 'changed'):
            driver.publish(self.root, base, {'shop.py': 'x=0'})
        self.assertEqual(self.path.read_text(), '# new work')
        (self.root / 'alias.py').symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, 'link'):
            driver.snapshot(self.root)

    def test_second_write_fails_rolls_back_first_file(self):
        base = driver.snapshot(self.root)
        paths = set(self.root.iterdir())
        replace = Path.replace

        def fail_second(p, dest):
            if dest.name == 'test_shop.py':
                raise OSError('disk error')
            return replace(p, dest)

        with patch.object(Path, 'replace', fail_second), self.assertRaises(OSError):
            driver.publish(self.root, base, {'shop.py': 'x=0', 'test_shop.py': 'y=1'})
        self.assertEqual(set(self.root.iterdir()), paths)
        self.assertEqual(driver.snapshot(self.root), base)

    def test_task_bullets_and_repair_across_modules(self):
        (self.root / 'label.py').write_text('heading="before"')
        answers = [dict(CHECKS, p2='from label import heading\nassert heading == "after"'),
                   FIX, dict(target='label.py', code='heading="after"')]
        result = driver.solve(self.root, 'Edit both\n- Two decimals\n- Replace heading',
                              lambda b: response(answers.pop(0)), calls=3)
        self.assertEqual(result['changed'], ['label.py', 'shop.py'])
        self.assertEqual(result['requirements']['p2'], 'Replace heading')

    def test_ranking_documents_caller_and_protected_source(self):
        files = {'a.py': 'a=4\n' * 1900, 'orders.py': 'def pay(): pass',
                 'sale.py': 'from orders import pay', 'test_pay.py': 'import orders',
                 'GOAL.md': 'Read docs/terms.md', 'docs/terms.md': '- Do not edit sale.py.\n- Fix orders.py.'}
        prefix, editable, needs = driver.context(files, 'Read GOAL.md', None)
        self.assertIn('from orders import pay', prefix)
        self.assertEqual(list(needs), ['p1', 'p2'])
        self.assertNotIn('sale.py', editable)
        self.assertNotIn('test_pay.py', editable)
        self.assertEqual(len(driver.context(files, 'Read GOAL.md', 'split')[2]), 1)
        self.assertNotIn('shop.py:tax', driver.targets({'shop.py': SOURCE}, 'blocks'))

    def test_stops_on_time_and_reports_only_successful_checks(self):
        with self.assertRaises(TimeoutError):
            self.solve([CHECKS, FIX], seconds=0)
        r = self.solve([CHECKS, FIX, FIX], without='sample')
        self.assertTrue(r['complete'])
        self.assertEqual(len(self.sent), 2)

    def test_switches_change_the_wire(self):
        for part, key in [('grammar', 'response_format'), ('short', 'chat_template_kwargs'), ('cache', 'cache_prompt')]:
            messages = []
            driver.ask(lambda b: messages.append(b) or response({}), '', {}, 10, part)
            self.assertFalse(messages[0].get(key))

    def test_feedback_and_restart_can_be_removed_separately(self):
        broken = dict(FIX, code='(')
        result = self.solve([CHECKS, broken, broken], without='feedback')
        self.assertIn('restart', [item[2] for item in result['attempts']])
        self.assertNotIn('First failure', self.sent[-1]['messages'][0]['content'])
        self.sent.clear()
        result = self.solve([CHECKS, broken, broken], without='restart')
        self.assertNotIn('restart', [item[2] for item in result['attempts']])
        self.assertIn('First failure', self.sent[-1]['messages'][0]['content'])

import contextlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from bench import local_compare as bench
from bench import local_driver


def rows(alone, driver):
    wins = {'alone': alone, 'driver': driver}
    return [dict(task=t, rep=r, way=w, solved=r <= wins[w].get(t, 0))
            for t, r, w in bench.schedule(bench.TASKS)]


class LocalCompare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_strict_gate_and_no_partial_decisions(self):
        a, b, c, d = bench.TASKS[:4]
        self.assertTrue(bench.grade(rows({a: 1}, {b: 2}))['keep'])
        self.assertFalse(bench.grade(rows({a: 2}, {a: 1, b: 2, c: 2}))['keep'])
        self.assertFalse(bench.grade(rows({a: 2, b: 2}, {a: 2, b: 2, c: 2}))['keep'])
        self.assertTrue(bench.grade(rows({a: 2, b: 2}, {a: 2, b: 2, c: 2, d: 1}))['keep'])
        self.assertFalse(bench.grade(rows({}, {}))['keep'])
        data = rows({}, {a: 2})
        self.assertIsNone(bench.grade(data[:-1])['keep'])
        with self.assertRaises(ValueError):
            bench.grade(data + data[:1])

    def test_all_pairs_have_reverse_order_and_identical_limits(self):
        jobs = list(bench.schedule(bench.TASKS))
        self.assertEqual(len(set(jobs)), 32)
        for i in range(0, 16, 2):
            self.assertEqual(jobs[i][0], jobs[i + 16][0])
            self.assertEqual(jobs[i][2], jobs[i + 17][2])
            self.assertNotEqual(jobs[i][2], jobs[i + 1][2])
        self.assertLess(32 * bench.SECONDS, 7200)
        with patch.object(bench.common_host, 'run') as host:
            bench.plain(1234, 33, 'test', {})
            self.assertEqual(host.call_args.kwargs['limit'], bench.CALLS)
            self.assertEqual(host.call_args.kwargs['timeout'], bench.SECONDS)
            self.assertFalse(host.call_args.kwargs['init_git'])

    def test_untouched_old_tests_in_all_eight_projects(self):
        tasks = bench.cases(None)
        self.assertEqual(len(tasks), 8)
        self.assertEqual(sum(len(case[3]) for case in tasks.values()), 50)
        for prompt, files, dirty, checks in tasks.values():
            base = {**files, **dirty}
            text, editable, needs = local_driver.context(base, prompt, None)
            self.assertTrue(needs)
            self.assertTrue(editable)
            self.assertTrue(all(source not in text for source in checks.values()))
            self.assertTrue(all(v in ('', 'skipped') for v in local_driver.check(base, {}, 5).values()))

    def test_driver_forwards_no_grader_and_grades_after_exit(self):
        prompt, initial, dirty = 'Change value to two', {'code.py': 'value=0'}, {'code.py': 'value=1'}
        hidden = {'private': 'private check text'}
        replies = [dict(p1='from code import value\nassert value == 2'), dict(target='code.py', code='value=2')]
        sent = []

        def fake(url, body, left):
            self.assertNotIn('private', json.dumps(body))
            self.assertIn('value=1', json.dumps(body))
            self.assertLess(left, bench.SECONDS)
            self.assertLessEqual(body['max_tokens'], bench.ANSWER)
            sent.append(body)
            return dict(choices=[dict(finish_reason='stop', message=dict(content=json.dumps(replies.pop(0))))],
                        timings=dict(prompt_n=5, cache_n=1, predicted_n=8, prompt_ms=20, predicted_ms=100))

        def score(files, checks):
            self.assertEqual(checks, hidden)
            self.assertEqual(files['code.py'], 'value=2\n')
            self.assertFalse(replies)
            return []

        with patch.object(bench, 'endpoint', return_value=True) as endpoint, \
                patch.object(local_driver, 'request', fake), patch.object(bench.isolated, 'child', local_driver.child), \
                patch.object(bench.hosted_check, 'failures', score):
            row = bench.trial(2, 'case', 1, 'driver', (prompt, initial, dirty, hidden), 'sample', Mock(poll=lambda: None))
        endpoint.assert_called_once_with(2, '/slots/0?action=erase', 'POST')
        self.assertTrue(row['solved'])
        self.assertEqual(row['new'], 10)
        self.assertEqual(row['uncounted'], 0)
        self.assertEqual([x['seed'] for x in sent], [row['seed']] * 2)

    def test_no_result_after_server_death_and_no_pass_after_timeout(self):
        case = ('task', {}, {}, {'a': 'pass'})
        process = Mock()
        result = dict(exit=0, seconds=bench.SECONDS + 1, calls=[{}], leftovers=0, result={})
        with patch.object(bench, 'endpoint', return_value=True), patch.object(bench, 'plain', return_value=result), \
                patch.object(bench.hosted_check, 'failures', return_value=[]) as grade:
            process.poll.return_value = -9
            self.assertIsNone(bench.trial(2, 'case', 1, 'alone', case, None, process))
            grade.assert_not_called()
            process.poll.return_value = None
            self.assertFalse(bench.trial(2, 'case', 1, 'alone', case, None, process)['solved'])

    def test_memory_and_load(self):
        with patch.object(bench, 'spare', side_effect=[49, 50, 50]), \
                patch.object(bench.os, 'getloadavg', side_effect=[(26,), (25,)]):
            self.assertFalse(bench.ready())
            self.assertFalse(bench.ready())
            self.assertTrue(bench.ready())

    def test_server_must_honor_the_schema(self):
        def answer(content):
            return dict(choices=[dict(finish_reason='stop', message=dict(content=content))])
        with patch.object(local_driver, 'request', side_effect=[answer('1'), answer('{"probe":"ready"}')]):
            with self.assertRaises(ValueError):
                bench.check_server(1)
            bench.check_server(1)

    def test_confirmation_needs_a_win_and_freezes_both_model_names(self):
        dev = self.root / 'development' / bench.MODEL / 'full'
        dev.mkdir(parents=True)
        (self.root / 'holdout').mkdir()
        models = ('first', 'second')
        with patch.object(bench, 'OUT', self.root):
            with self.assertRaisesRegex(ValueError, 'win'):
                bench.confirm({}, models)
            for i, row in enumerate(rows({}, {bench.TASKS[0]: 2})):
                (dev / f'run-{i}.json').write_text(json.dumps(row))
            code = bench.file_hash(Path(local_driver.__file__))
            (dev / 'plan.json').write_text(json.dumps(dict(code=['runner', code])))
            bench.confirm({}, models)
            bench.confirm({}, reversed(models))
            with self.assertRaisesRegex(ValueError, 'changed'):
                bench.confirm({}, ('first', 'third'))
            with self.assertRaisesRegex(ValueError, 'changed'):
                bench.confirm({'changed': True}, models)

    def test_resume_freezes_inputs_and_preserves_interruption(self):
        saved = {}
        def fake_trial(port, t, rep, w, *args):
            key = t, rep, w
            if len(saved) == 1 and not list(self.root.glob('interrupted-*')):
                return None
            self.assertNotIn(key, saved)
            saved[key] = dict(task=t, rep=rep, way=w, solved=False, calls=1, uncounted=0)
            return saved[key]

        def run():
            return bench.compare(self.root, dict.fromkeys(bench.TASKS), None, Path('fake'),
                                 Path('model'), time.monotonic() + 1000)

        with patch.object(bench, 'engine', side_effect=lambda *a: contextlib.nullcontext((1, None))), \
                patch.object(bench, 'check_server'), \
                patch.object(bench, 'file_hash', return_value='digest'), patch.object(bench, 'ready', return_value=True), \
                patch.object(bench.isolated, 'evaluate', return_value='passed'), patch.object(bench, 'trial', fake_trial), \
                patch('builtins.print'):
            self.assertEqual(len(run()), 1)
            self.assertEqual(len(run()), 32)
            self.assertEqual(len(run()), 32)
            self.assertEqual(len(list(self.root.glob('interrupted-*'))), 1)
            with patch.object(bench, 'SECONDS', 100):
                with self.assertRaisesRegex(ValueError, 'plan changed'):
                    run()

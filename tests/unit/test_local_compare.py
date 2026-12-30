import contextlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from bench import local_compare as bench
from bench import local_driver


def rows(alone, driver, off=None):
    wins = {'alone': alone, 'driver': driver, 'off': off or {}}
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

    def test_stronger_baseline_and_independent_setting_result(self):
        a, b, c, d = bench.TASKS[:4]
        plain, off = {a: 2}, {a: 2, b: 2}
        verdict = bench.grade(rows(plain, {a: 2, b: 2, c: 2}, off))
        self.assertTrue(verdict['ship_off'])
        self.assertEqual(verdict['baseline'], ['off'])
        self.assertFalse(verdict['keep'])
        self.assertTrue(bench.grade(rows(plain, {**off, c: 2, d: 1}, off))['keep'])
        verdict = bench.grade(rows(plain, {b: 2, c: 2}, {b: 2}))
        self.assertEqual(verdict['baseline'], ['alone', 'off'])
        self.assertEqual(verdict['lost'], [a])
        self.assertFalse(verdict['keep'])
        verdict = bench.grade(rows(plain, {b: 2, c: 2, d: 2}, {b: 2, c: 2}))
        self.assertFalse(verdict['ship_off'])
        self.assertEqual(verdict['off_lost'], [a])
        self.assertIsNone(bench.grade(rows(plain, off)[:-1])['ship_off'])

    def test_all_triples_rotate_across_tasks_and_rounds(self):
        jobs = list(bench.schedule(bench.TASKS))
        self.assertEqual(len(set(jobs)), 48)
        self.assertEqual([r for t, r, w in jobs], [1] * 24 + [2] * 24)
        for i in range(0, 24, 3):
            task = jobs[i][0]
            ways = [w for t, r, w in jobs[i:i + 3]]
            self.assertCountEqual(ways, ['alone', 'off', 'driver'])
            self.assertEqual(jobs[i + 24:i + 27], [(task, 2, w) for w in ways[1:] + ways[:1]])
            if i < 21:
                self.assertEqual(jobs[i + 3][2], ways[1])

    def test_off_changes_only_template_on_every_host_call(self):
        with patch.object(bench.common_host, 'run') as host, patch.object(bench.local_tasks, 'stream') as stream:
            for off in (False, True):
                bench.plain(1234, 33, 'test', {}, thinking_off=off)
                config = host.call_args.kwargs
                self.assertEqual(config['limit'], 50)
                self.assertEqual(config['timeout'], 400)
                self.assertFalse(config['init_git'])
                config['forward'](dict(stream=True, messages=[], chat_template_kwargs=dict(other=True)))
                body = json.loads(stream.call_args.args[1])
                if not off:
                    original = body
                else:
                    self.assertIs(body['chat_template_kwargs'].pop('enable_thinking'), False)
                    self.assertEqual(body, original)
            with patch.object(bench.local_tasks, 'ask') as ask:
                config['forward'](dict(messages=[]))
                self.assertEqual(json.loads(ask.call_args.args[3])['chat_template_kwargs'], {'enable_thinking': False})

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
            row = bench.trial(2, 'case', 1, 'driver', (prompt, initial, dirty, hidden), 'sample',
                              Mock(poll=lambda: None), self.root)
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

    def test_bad_envelopes_do_not_break_logging_or_scoring(self):
        case = ('Set value to two', {'value.py': 'x=1'}, {}, {'hidden': 'private'})
        valid = [dict(target='value.py', code='x=2'), dict(p1='from value import x\nassert x == 2')]
        answers = [dict(choices=[None], timings={'predicted_n': 'bad'}), ['invalid']]
        answers += [dict(choices=[dict(finish_reason='stop', message=dict(content=json.dumps(r)))]) for r in valid]
        with patch.object(bench, 'endpoint', return_value=True), patch.object(local_driver, 'request', side_effect=answers), \
                patch.object(bench.isolated, 'child', local_driver.child), patch.object(bench.hosted_check, 'failures', return_value=[]):
            row = bench.trial(2, 'case', 1, 'driver', case, 'sample', Mock(poll=lambda: None), self.root)
        self.assertTrue(row['solved'])
        self.assertEqual(row['uncounted'], 4)
        self.assertEqual(row['calls'], 4)
        log = (self.root / row['detail']['trace']).read_text()
        self.assertEqual([json.loads(line)['reply'] for line in log.splitlines()], answers)
        self.assertNotIn('private', log)
        self.assertNotIn('x=2', json.dumps(row))

    def test_not_proven_file_survives_cleanup_and_is_scored_separately(self):
        case = ('Set value to two', {'value.py': 'x=1'}, {}, {'hidden': 'from value import x\nassert x == 2'})
        replies = [dict(p1='from value import x\nassert x == 3'), dict(target='value.py', code='x=2')]

        def fake(url, body, left):
            if not replies:
                raise TimeoutError()
            return dict(choices=[dict(finish_reason='stop', message=dict(content=json.dumps(replies.pop(0))))])

        def score(files, checks):
            return [] if files['value.py'] == 'x=2\n' else ['hidden']

        with patch.object(bench, 'endpoint', return_value=True), patch.object(local_driver, 'request', fake), \
                patch.object(bench.isolated, 'child', local_driver.child), patch.object(bench.hosted_check, 'failures', score):
            row = bench.trial(2, 'case', 1, 'driver', case, None, Mock(poll=lambda: None), self.root)
        self.assertFalse(row['solved'])
        self.assertEqual(row['failed'], ['hidden'])
        self.assertEqual(row['detail']['status'], 'not proven')
        self.assertEqual(row['detail']['candidate_failed'], [])
        self.assertEqual(json.loads((self.root / row['detail']['saved']).read_text()), {'value.py': 'x=2\n'})

    def test_memory_and_load(self):
        with patch.object(bench, 'spare', side_effect=[49, 50, 50]), \
                patch.object(bench.os, 'getloadavg', side_effect=[(26,), (25,)]):
            self.assertFalse(bench.ready())
            self.assertFalse(bench.ready())
            self.assertTrue(bench.ready())

    def test_server_must_honor_the_schema(self):
        def answer(content):
            return dict(choices=[dict(finish_reason='stop', message=dict(content=content))])
        def template(port, method, path, body):
            self.assertEqual(path, '/apply-template')
            off = json.loads(body).get('chat_template_kwargs') == {'enable_thinking': False}
            return 200, '', json.dumps(dict(prompt='short' if off else 'long'))
        with patch.object(bench.local_tasks, 'ask', return_value=(200, '', '{"prompt":"same"}')):
            with self.assertRaisesRegex(RuntimeError, 'thinking off'):
                bench.check_server(1)
        with patch.object(bench.local_tasks, 'ask', template), \
                patch.object(local_driver, 'request', side_effect=[answer('1'), answer('{"probe":"ready"}')]):
            with self.assertRaises(ValueError):
                bench.check_server(1)
            bench.check_server(1)

    def test_preflight_saves_and_replays_both_success_and_bad_replies(self):
        fix = dict(target='scale.py:triple', code='def triple(n): return 3 * n')
        check = dict(p1='from scale import triple\nassert triple(0) == 0')
        for i, sequence in enumerate(([fix, check], [fix, {}, {}], [{}, {}, {}])):
            folder = self.root / str(i)
            folder.mkdir()
            answers = [dict(choices=[dict(finish_reason='stop', message=dict(content=json.dumps(r)))])
                       for r in sequence]
            with patch.object(local_driver, 'request', side_effect=answers) as server, \
                    patch.object(bench.isolated, 'child', local_driver.child), patch('builtins.print') as report:
                bench.rehearse(1, folder)
            self.assertEqual(server.call_count, len(answers))
            self.assertEqual(report.call_args.args[-1], i == 0)
            trace, = folder.iterdir()
            self.assertEqual([json.loads(s)['reply'] for s in trace.read_text().splitlines()], answers)

    def test_confirmation_needs_a_win_and_freezes_both_model_names(self):
        dev = self.root / bench.SERIES / 'development' / bench.MODEL / 'full'
        dev.mkdir(parents=True)
        (self.root / bench.SERIES / 'holdout').mkdir()
        models = ('first', 'second')
        with patch.object(bench, 'OUT', self.root):
            with self.assertRaisesRegex(ValueError, 'win'):
                bench.confirm({}, models)
            code = bench.file_hash(Path(local_driver.__file__))
            plan = dict(series=bench.SERIES, tasks=sorted(bench.TASKS), code=['runner', code])
            (dev / 'plan.json').write_text(json.dumps(plan))
            for i, row in enumerate(rows({}, {bench.TASKS[0]: 2})):
                (dev / f'run-{i:02}.json').write_text(json.dumps(dict(row, plan=bench.digest(plan))))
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

        def run(seconds=1000):
            return bench.compare(self.root, bench.cases(None), None, Path('fake'),
                                 Path('model'), time.monotonic() + seconds)

        with patch.object(bench, 'engine', side_effect=lambda *a: contextlib.nullcontext((1, None))), \
                patch.object(bench, 'check_server'), patch.object(bench, 'rehearse'), \
                patch.object(bench, 'file_hash', return_value='digest'), patch.object(bench, 'ready', return_value=True), \
                patch.object(bench.isolated, 'evaluate', return_value='passed'), patch.object(bench, 'trial', fake_trial), \
                patch('builtins.print'):
            self.assertEqual(len(run(400)), 0)
            self.assertEqual(len(run()), 1)
            self.assertEqual(len(run()), 48)
            self.assertEqual(len(run()), 48)
            self.assertEqual(list(saved), list(bench.schedule(bench.TASKS)))
            self.assertEqual(len(list(self.root.glob('interrupted-*'))), 1)
            with patch.object(bench, 'SECONDS', 100):
                with self.assertRaisesRegex(ValueError, 'plan changed'):
                    run()

    def test_old_rows_cannot_enter_new_series_even_with_matching_schedule(self):
        plan = dict(series=bench.SERIES, tasks=sorted(bench.TASKS))
        first = rows({}, {})[0]
        for name in ('active.json', 'run-00.json'):
            folder = self.root / name[:-5]
            folder.mkdir()
            path = folder / name
            path.write_text(json.dumps(first))
            with self.assertRaisesRegex(ValueError, 'without a plan'):
                bench.freeze(folder, plan)
            (folder / 'plan.json').write_text(json.dumps(plan))
            for old in (first, dict(first, plan='earlier')):
                path.write_text(json.dumps(old))
                with self.assertRaisesRegex(ValueError, 'cannot mix'):
                    bench.freeze(folder, plan)
                self.assertEqual(json.loads(path.read_text()), old)
            current = dict(first, plan=bench.digest(plan))
            path.write_text(json.dumps(current))
            self.assertEqual(bench.freeze(folder, plan), [current])
            self.assertEqual(bench.freeze(folder, plan), [current])

    def test_full_length_runs_stop_and_resume_mid_round(self):
        clock = [0]
        def finish(port, task, rep, way, *args):
            clock[0] += 400
            return dict(task=task, rep=rep, way=way, solved=False, calls=1, uncounted=0)

        with patch.object(bench, 'engine', side_effect=lambda *a: contextlib.nullcontext((1, None))), \
                patch.object(bench, 'check_server'), patch.object(bench, 'rehearse'), \
                patch.object(bench, 'file_hash', return_value='digest'), \
                patch.object(bench, 'ready', return_value=True), patch.object(bench.isolated, 'evaluate', return_value='passed'), \
                patch.object(bench, 'trial', finish), patch.object(time, 'monotonic', lambda: clock[0]), patch('builtins.print'):
            for invocation in range(3):
                start = clock[0]
                result = bench.compare(self.root, bench.cases(None), None, Path('fake'), Path('model'), start + 7170)
                self.assertLess(clock[0] - start, 7200)
                self.assertEqual([(r['task'], r['rep'], r['way']) for r in result],
                                 list(bench.schedule(bench.TASKS))[:len(result)])
                if invocation < 2:
                    self.assertIsNone(bench.grade(result)['keep'])
            self.assertEqual(len(result), 48)

"""Offline checks for the local comparison. No sockets, hosts or credentials."""
from contextlib import nullcontext
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from bench.cloud import __main__ as cli
from bench.cloud import comparisons, hosts, kernel, machine, relay, restore
from bench.runner import digest

DEV = dict(suite='relay-dev', model='ornith', without='loop')
FINAL = dict(suite='relay-final', model='ornith', tasks=[f'case{i:02}' for i in range(12)])
RATE = dict(width=4, servers=2, seconds=100)


def records(plan=FINAL):
    return [dict(job, exit=0, solved=True, broken=[], failed=[], errors=[], prompt=job['task'],
                 read=200, written=30, turns=3, seconds=100)
            for wave in kernel.schedule(plan, [], RATE, 'kaggle/a') for job in wave]


class Relay(unittest.TestCase):
    def test_time_budget(self):
        for plan, servers, setup, expected in [
                (DEV, 2, 850, (2, 900, 21600)), (FINAL, 2, 850, (2, 900, 32400)),
                (dict(DEV, model='qwen'), 1, 1500, (2, 340, 7200)),
                (dict(FINAL, model='qwen'), 1, 1500, (2, 310, 21600))]:
            width, seconds, limit = relay.budget(plan)
            self.assertEqual((width, seconds, limit), expected)
            waves = kernel.schedule(plan, [], dict(width=width, servers=servers), 'gpu')
            retry = int(plan['suite'] == 'relay-final')
            self.assertLess(setup + (len(waves) + retry) * 2 * (seconds + 10), limit)

    def test_cold_slots(self):
        engines = [(11, None), (12, None)]
        warm = [dict(read=400, write=24, elapsed=36, port=p, slot=i)
                for p, _ in engines for i in range(2)]
        cold = warm[:-1] + [dict(warm[-1], read=4, elapsed=165)]
        save = Mock()
        with patch.object(machine, 'measure', side_effect=[cold, warm, cold, warm, warm]) as measure:
            self.assertEqual(kernel.warm_slots(engines, 2, save), warm)
        self.assertEqual(measure.call_count, 5)
        measure.assert_called_with(engines, 2, kernel.fixture, 12288)
        self.assertEqual([c.kwargs['samples'] for c in save.call_args_list], [cold, warm, cold, warm, warm])
        with patch.object(machine, 'measure', return_value=cold), self.assertRaises(RuntimeError):
            kernel.warm_slots(engines, 2, save)

    def test_long_prompt(self):
        source = cli.ROOT / 'skills/forkwing/scripts/check.py'
        def request(port, path, body, timeout=180):
            if path == '/tokenize':
                self.assertEqual(body['content'], source.read_text())
                return dict(tokens=list(range(15000)))
            self.assertEqual(path, '/completion')
            self.assertFalse(body['cache_prompt'])
            self.assertGreater(timeout, 260)
            self.assertEqual(body['prompt'], list(range(12288)))
            return dict(id_slot=body['id_slot'], timings=dict(predicted_n=128, prompt_n=12290,
                        prompt_per_second=410, predicted_per_second=23))
        with patch.object(machine, 'request', request):
            samples = machine.measure([(14, None)], 2, lambda ready: ready.wait(2), 12288)
        self.assertEqual([(r['slot'], r['prompt_n']) for r in samples], [(0, 12290), (1, 12290)])

    def check_recovery(self, count, error, stage='measure'):
        done = records()[:count]
        events = []
        if done:
            events = [dict(clock=RATE), dict(start=done, reserved=count)]
            events.extend(dict(finish=row) for row in done)
            events = [dict(e, plan=FINAL, seq=i, machine='kaggle/a') for i, e in enumerate(events)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(tempfile, 'tempdir', tmp), \
                patch.object(kernel, 'Path', return_value=Path(tmp)), patch.object(kernel, 'signal'), \
                patch.object(kernel, 'subprocess') as system, patch.object(kernel, 'hosts'), \
                patch.object(kernel, 'machine') as cloud, patch.object(kernel, 'fixture', return_value=1), \
                patch.object(relay, 'prepare'), patch('sys.stdout', io.StringIO()):
            system.check_output.return_value = 'T4\nT4'
            kernel.hosts.egress.return_value = 'offline'
            cloud.servers.return_value = nullcontext([(11, None), (12, None)])
            cloud.measure.return_value = [dict(read=400, write=24, elapsed=36)] * 4
            getattr(cloud, stage).side_effect = error
            with self.assertRaises(type(error)):
                kernel.run(FINAL, events, 'kaggle', 'b')
            log = cli.events(Path(tmp))
        rows = restore(FINAL, log)
        self.assertEqual(rows, done)
        self.assertEqual(log[-1]['reserved'], count)
        cli.resume(FINAL, log, rows, 'kaggle/b')
        self.assertEqual(kernel.schedule(FINAL, rows, RATE, 'kaggle/c')[0][0]['order'], count)

    def test_warm_failure_before_first_wave(self):
        self.check_recovery(0, RuntimeError('cold'))

    def test_warm_failure_after_four_sessions(self):
        self.check_recovery(4, TimeoutError('probe'))

    def test_setup_failure_keeps_reservations(self):
        for stage in ('install', 'servers', 'check_wire'):
            with self.subTest(stage=stage):
                self.check_recovery(4, RuntimeError('setup'), stage)

    def test_selected_sources(self):
        # Exercise the archive check before these files have a commit.
        def git(command, cwd):
            if command[1] != 'archive':
                return b'fixture'
            paths = command[command.index('--') + 1:]
            self.assertIn('skills/forkwing/scripts/local.py', paths)
            self.assertIn('bench/cloud/relay.py', paths)
            data = io.BytesIO()
            with cli.tarfile.open(fileobj=data, mode='w:gz') as tar:
                for path in paths:
                    if (cwd / path).exists():
                        tar.add(cwd / path, arcname=path)
            return data.getvalue()
        with patch.object(cli.subprocess, 'check_output', git):
            cli.archive('HEAD', 'relay-dev')

    def test_rate_limit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'STORE', Path(tmp)), \
                patch.object(cli.time, 'time', return_value=100), patch.object(cli.time, 'sleep') as sleep, \
                patch.object(cli.subprocess, 'check_output'):
            cli.kaggle('status', 'one')
            cli.kaggle('status', 'two')
            sleep.assert_called_once_with(30)

    def test_seed_on_weak_finish(self):
        plan = dict(suite='weak', model='ornith')
        wave = kernel.schedule(plan, [], dict(RATE, width=3), 'kaggle/a')[0]
        events = [dict(clock=wave[0]['rate']), dict(start=wave)]
        for job in wave:
            row = dict(job, exit=0, seed=123, solved=True, calls=1, uncounted=0, http=[200])
            events.append(dict(finish=row))
        events[2]['finish']['uncounted'] = 1
        rows = restore(plan, [dict(e, plan=plan, seq=i, machine='kaggle/a') for i, e in enumerate(events)])
        self.assertEqual(comparisons(plan, rows)[1], [0, 1, 2])

    def test_schedule(self):
        for plan, size in [(DEV, 80), (dict(DEV, model='qwen'), 30), (FINAL, 120)]:
            self.assertEqual(cli.total(plan), size)
            waves = kernel.schedule(plan, [], RATE, 'kaggle/a')
            self.assertEqual(sum(map(len, waves)), size)
            for wave in waves:
                self.assertEqual(len(set((j['gpu'], j['slot']) for j in wave[::2])), len(wave) // 2)
                for a, b in zip(wave[::2], wave[1::2]):
                    self.assertEqual({a['way'], b['way']}, set(relay.WAYS))
                    for key in ('machine', 'host', 'task', 'rate', 'gpu', 'slot', 'seed'):
                        self.assertEqual(a[key], b[key])
        self.assertEqual([j['host'] for j in records(DEV)[::2]], list(relay.HOSTS) * 8)

    def test_two_legs(self):
        events, order = [], []
        def save(**fields):
            events.append(dict(plan=DEV, machine='kaggle/a', seq=len(events), **fields))
        def execute(job, engines, barrier, cases):
            barrier.wait(timeout=2)
            order.append(job['index'])
            return dict(job, exit='timeout', solved=False)
        save(clock=RATE)
        wave = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0]
        with patch.object(kernel, 'execute', execute):
            kernel.dispatch([wave], [], 1, False, save, time.monotonic() + 60, {})
        self.assertEqual(events[1]['reserved'], len(wave))
        for n in (2, 3, 10, len(events) - 1, len(events)):
            prefix = events[:n]
            rows = restore(DEV, prefix)
            self.assertFalse(cli.complete(prefix, rows, 'kaggle/a'))
            cli.resume(DEV, prefix, rows, 'kaggle/a')
            self.assertEqual(len(rows), len(wave))
            with self.assertRaises(SystemExit):
                cli.resume(DEV, prefix, rows, 'kaggle/b')
        with self.assertRaises(ValueError):
            restore(DEV, [events[0], dict(events[1], reserved=2)])
        self.assertEqual(sorted(order[:8]), list(range(0, 16, 2)))
        self.assertEqual(sorted(order[8:]), list(range(1, 16, 2)))
        self.assertFalse(comparisons(DEV, restore(DEV, events))[1])
        partial = restore(DEV, events[:-1])
        self.assertEqual(len(comparisons(DEV, partial)[1]), 2)

    def test_pull_old_runs(self):
        for commit, model in [('2a70aad', 'ornith'), ('30d6aa6', 'ornith'),
                              ('d720eea', 'ornith'), ('d720eea', 'qwen'),
                              ('fb279cb', 'ornith'), ('fb279cb', 'qwen')]:
            plan = dict(DEV, commit=commit, model=model, standin=False)
            options = ['--without', 'loop'] if commit == '2a70aad' else []
            if not options:
                plan.update(think='', without='')
            name = 'forkwing-relay-dev-' + model + ('-254637' if options else '')
            slug = name + '-' + '0'*16
            if commit == '30d6aa6':
                options = ['--run', slug]
            wave = kernel.schedule(plan, [], RATE, 'kaggle/' + slug)[0][:2]
            if 'think' not in plan:
                for job in wave:
                    job.pop('think')
            log = [dict(clock=RATE), dict(start=wave)]
            if commit in ('d720eea', 'fb279cb'):
                log[-1]['reserved'] = 2
                log.insert(0, dict(warmup=1, ready=True, samples=[]))
            log.extend(dict(finish=dict(job, exit='timeout', solved=False)) for job in wave)
            if commit == 'fb279cb':
                log[-1]['finish'].update(server_errors=[dict(status=400, message='old diagnostic')])
            log.append(dict(reserved=2))
            lines = [cli.pack(dict(event, seq=i, plan=plan, machine='kaggle/' + slug)) for i, event in enumerate(log)]
            with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'STORE', Path(tmp)), \
                    patch.object(cli, 'remote', return_value=slug), patch('sys.stdout', io.StringIO()), \
                    patch.object(cli, 'kaggle', side_effect=['complete', '', '\n'.join('FW1 ' + l for l in lines)]), \
                    patch('sys.argv', ['cloud', 'pull', '--suite', 'relay-dev', '--model', model, *options]):
                folder = Path(tmp) / slug
                folder.mkdir()
                if '--run' not in options:
                    (Path(tmp) / name).write_text('kaggle ' + slug)
                (folder / 'plan.json').write_text(json.dumps(plan))
                (folder / 'records').touch()
                cli.main()
                self.assertEqual(len((folder / 'runs.jsonl').read_text().splitlines()), 2)

    def test_interruption(self):
        rows = records()[:2]
        rows[0].update(exit='interrupted', solved=False)
        self.assertEqual(comparisons(FINAL, rows)[1], [0, 1])
        remaining = kernel.schedule(FINAL, rows, RATE, 'kaggle/b')
        self.assertEqual([j['order'] for wave in remaining for j in wave], list(range(2, 120)))
        done = rows + records()[2:]
        again, = kernel.schedule(FINAL, done, RATE, 'kaggle/b')
        self.assertEqual([j['index'] for j in again], [120, 121])
        self.assertEqual([j['order'] for j in again], [0, 1])
        second = [dict(j, exit='launch failed', solved=False) for j in again]
        self.assertEqual(comparisons(FINAL, done + second), (second + done[2:], []))
        with self.assertRaises(ValueError):
            comparisons(FINAL, done + second + second)
        for code in ('timeout', 1):
            rows[0]['exit'] = code
            self.assertEqual(comparisons(FINAL, rows)[1], [])

    def test_finish_queue_before_one_retry(self):
        events = []
        def save(**fields):
            events.append(dict(plan=FINAL, machine='kaggle/a', seq=len(events), **fields))
        def execute(job, *_):
            fail = job['order'] == 1 or job['index'] == 2
            return dict(job, exit=0, solved=not fail, interruption=fail, errors=[], failed=[], broken=[],
                        seconds=10, read=5, written=1, turns=1)
        save(clock=RATE)
        with patch.object(kernel, 'execute', execute):
            for expected in [list(range(120)), [0, 1, 2, 3], []]:
                rows = restore(FINAL, events)
                waves = kernel.schedule(FINAL, rows, RATE, 'kaggle/a')
                self.assertEqual([j['order'] for wave in waves for j in wave], expected)
                self.assertFalse(kernel.dispatch(waves, [], 1, False, save, time.monotonic() + 60, {}))
        result = relay.report(FINAL, *comparisons(FINAL, rows))
        self.assertEqual(result['verdict'], 'incomplete')
        self.assertEqual((result['plain_only'], result['relay_only']), (0, 0))
        self.assertIn('Missing after retry: pi / case00. Neither side counts.', result['table'])
        self.assertTrue(any('| All | plain | 59/59 |' in line for line in result['table']))

    def test_dead_server_stops_queue(self):
        waves = kernel.schedule(DEV, [], RATE, 'kaggle/a')
        proc = Mock()
        proc.poll.side_effect = [None, 1]
        save = Mock()
        with patch.object(kernel, 'parallel') as run, patch('builtins.print'), \
                patch.object(machine, 'request', return_value={'status': 'ok'}):
            self.assertTrue(kernel.dispatch(waves, [(17, proc)], 1, False, save, time.monotonic() + 60, {}))
        self.assertEqual(run.call_count, 1)
        save.assert_called_once_with(start=waves[0], reserved=len(waves[0]))

    def test_live_server_stops_before_either_side(self):
        waves = kernel.schedule(FINAL, [], RATE, 'kaggle/a')
        engines = [(port, Mock(poll=lambda: None)) for port in (17, 18)]
        for sides in (0, 1, 2):
            def health(port, path, timeout):
                self.assertEqual(path, '/health')
                self.assertIn(timeout, (2, 5, 30))
                if port == 18 and run.call_count == sides:
                    raise HTTPError('', 503, 'loading', {}, None)
                return {'status': 'ok'}
            save = Mock()
            with patch.object(kernel, 'parallel', return_value=False) as run, patch('builtins.print'), \
                    patch.object(machine, 'request', health), patch.object(time, 'sleep') as sleep:
                self.assertTrue(kernel.dispatch(waves, engines, 1, False, save, time.monotonic() + 60, {}))
            self.assertEqual(run.call_count, sides)
            self.assertEqual(save.call_count, int(sides > 0))
            self.assertEqual(sleep.call_count, 2)

    def test_server_recovers_before_reservation(self):
        wave = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0]
        replies = [TimeoutError(), {'status': 'loading'}, {'status': 'ok'}, {'status': 'ok'}]
        save = Mock()
        with patch.object(machine, 'request', side_effect=replies) as probe, patch.object(time, 'sleep'), \
                patch.object(kernel, 'parallel', return_value=False) as run:
            engines = [(17, Mock(poll=lambda: None))]
            self.assertFalse(kernel.dispatch([wave], engines, 1, False, save, time.monotonic() + 60, {}))
        save.assert_called_once_with(start=wave, reserved=len(wave))
        self.assertEqual(run.call_count, 2)
        self.assertEqual([c.kwargs['timeout'] for c in probe.call_args_list], [2, 5, 30, 2])

    def test_slow_health(self):
        def slow(port, path, timeout):
            if timeout < 2.2:
                raise TimeoutError()
            return {'status': 'ok'}
        with patch.object(machine, 'request', slow), patch.object(time, 'sleep'):
            self.assertTrue(machine.healthy(17, Mock(poll=lambda: None)))

    def test_server_fails_despite_health(self):
        rate = dict(RATE, width=2)
        waves = kernel.schedule(FINAL, [], rate, 'kaggle/a')[:2]
        engines = [(port, Mock(poll=lambda: None)) for port in (17, 18)]
        def save(**fields):
            events.append(dict(plan=FINAL, machine='kaggle/a', seq=len(events), **fields))
        def failing(port, slot):
            return port == 18 and slot < count and (len(events) - 2) // 4 == side
        def request(port, path, body=None, timeout=None):
            if path != '/health' and erase and failing(port, int(path[7])):
                raise HTTPError('', 503, 'loading', {}, None)
            return {'status': 'ok'}
        def proxy(port, slot, host, seed, usage, errors):
            usage.append(dict(read=1, written=1))
            # On the second side the host recovers after a failed call.
            return nullcontext((10, ([503] if failing(port, slot) else []) + [200] * side or [200]))
        with patch.object(machine, 'proxy', proxy), patch.object(machine, 'request', request), \
                patch.object(hosts, 'relay_trial', new=lambda *_: dict(exit=0, errors=[], solved=True)), \
                patch('builtins.print'):
            for side, erase, count in [(0, False, 2), (1, True, 2), (1, False, 2),
                                       (0, False, 1), (1, True, 1), (1, False, 1)]:
                events = []
                save(clock=rate)
                stopped = kernel.dispatch(waves, engines, 1, False, save, time.monotonic() + 60, {'case00': {}, 'case01': {}})
                self.assertEqual(bool(stopped), count == 2)
                rows = restore(FINAL, events)
                self.assertEqual(len(rows), 8 if stopped else 16)
                self.assertFalse(any(r['exit'] == 'interrupted' for r in rows))
                self.assertEqual(len(comparisons(FINAL, rows)[1]), count * 2)
                cli.resume(FINAL, events, rows, 'kaggle/a')

    def test_one_slot_fails_to_start(self):
        group = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0][:6:2]
        rows = []
        def proxy(port, slot, host, seed, usage, errors):
            if slot == 0:
                raise OSError()
            usage.append(dict(read=0, written=0))
            errors.append(dict(status=400, message='invalid request'))
            return nullcontext((10, [400]))
        with patch.object(machine, 'proxy', proxy), patch.object(machine, 'request'), \
                patch.object(hosts, 'relay_trial', side_effect=[RuntimeError(), dict(exit=1, errors=[], solved=False)]):
            kernel.parallel(group, [(17, Mock(poll=lambda: None))], lambda finish: rows.append(finish), {'spelling': {}})
        self.assertNotIn('server_errors', group[0])
        self.assertCountEqual([r['exit'] for r in rows], ['launch failed', 'launch failed', 1])
        for row in rows:
            if row['slot']:
                self.assertEqual(row['server_errors'], [dict(status=400, message='invalid request')])
            if row['exit'] == 1:
                self.assertFalse(row['interruption'])
                self.assertEqual((row['turns'], row['read'], row['written']), (1, 0, 0))

    def test_exact_sign_and_limits(self):
        rows = records()
        def result():
            return relay.report(FINAL, rows, [])
        plain = [r for r in rows if r['way'] == 'plain']
        other = [r for r in rows if r['way'] == 'relay']
        for r in plain[:4]:
            r.update(solved=False, changed=False, seconds=1)
        self.assertEqual(result()['verdict'], 'no win')
        plain[4].update(solved=False, changed=True, tested=False)
        self.assertEqual(result()['p'], 1/32)
        self.assertEqual(result()['median_ratio'], 1)
        self.assertEqual(result()['verdict'], 'win')
        self.assertIn('test not run', '\n'.join(result()['table']))
        for r in other:
            r.update(seconds=100.001)
        self.assertEqual(result()['verdict'], 'no win')
        for r in other:
            r.update(seconds=90)
        other[0].update(solved=False, broken=['old'])
        for r in plain[5:15]:
            r.update(solved=False)
        self.assertLess(result()['p'], .05)
        self.assertEqual(result()['verdict'], 'no win')
        other[0]['broken'] = []
        self.assertEqual(result()['verdict'], 'win')
        for r in other:
            if r['host'] == 'codex':
                r.update(solved=False)
        for r in plain:
            if r['host'] != 'codex' and r['task'] != 'case11':
                r.update(solved=False)
        self.assertLess(result()['p'], .05)
        self.assertEqual(result()['verdict'], 'no win')

    def test_tie_and_missing_data(self):
        rows = records()
        for r in rows:
            if r['way'] == 'relay':
                r.update(seconds=90)
        self.assertEqual(relay.report(FINAL, rows, [])['verdict'], 'win')
        self.assertEqual(relay.report(FINAL, rows, [0, 1])['verdict'], 'incomplete')
        self.assertEqual(relay.report(FINAL, rows[:-2], [])['verdict'], 'incomplete')
        for r in rows:
            if r['way'] == 'relay':
                r.update(seconds=90.001)
        self.assertEqual(relay.report(FINAL, rows, [])['verdict'], 'no win')
        rows[0]['read'] = None
        self.assertEqual(relay.report(FINAL, rows, [])['verdict'], 'incomplete')
        rows[0]['prompt'] = 'mismatch'
        with self.assertRaises(ValueError):
            relay.report(FINAL, rows, [])

    def test_parts_and_task_times(self):
        rows = records()[:12]
        for r in rows:
            if r['way'] == 'relay':
                r.update(parts=dict(requests=4, loops_stopped=1), seconds=82.4)
        rows[1].update(solved=False, exit='timeout')
        rows[2].update(parts={}, seconds=None, exit='interrupted', solved=False)
        table = relay.report(FINAL, rows, [])['table']
        self.assertIn('| Host | Counters received | loops_stopped | requests |', table)
        self.assertIn('| pi | 2/2 | 2 | 8 |', table)
        self.assertIn('| opencode | 0/1 | ? | ? |', table)
        self.assertIn('| pi | case00 | solved | 100 | time | 82.4 |', table)
        self.assertIn('| opencode | case00 | solved | 100 | error | ? |', table)
        self.assertIn('| pi | case01 | solved | 100 | solved | 82.4 |', table)

    def test_secondary(self):
        rows = records(DEV)[:2]
        rows[0].update(changed=True, tested=False, exit='timeout', solved=False)
        rows[1].update(changed=True, tested=True, hidden=True, failed=['old'], solved=False)
        result = relay.report(DEV, rows, [])
        self.assertIn('| pi | spelling | plain | time | yes | yes | yes | no |', result['table'])
        self.assertIn('| pi | spelling | relay | wrong change | yes | no | yes | yes |', result['table'])
        self.assertEqual(result['relay_only'], 0)
        self.assertIsNone(result['median_ratio'])
        rows[0].update(failed=None, broken=None, exit='interrupted')
        self.assertIn('| pi | spelling | plain | error | ? | ? | yes | no |', relay.report(DEV, rows, [])['table'])

    def test_replaced_attempts(self):
        first = records(DEV)[:2]
        first[0].update(solved=False, exit='interrupted', failed=None, broken=None)
        again = [dict(r, index=r['index'] + 2) for r in records(DEV)[:2]]
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'events', return_value=[]), \
                patch.object(cli, 'restore', return_value=first + again), patch('sys.stdout', out):
            cli.export(Path(tmp), DEV)
        self.assertIn('1/1 plain sessions finished normally', out.getvalue())
        self.assertIn('| pi | spelling | plain | error | ? | ? | ? | ? |', out.getvalue())

    def test_claude_events(self):
        # Shortened Claude Code 2.1.358 stream. A rejected tool can be followed by a good call.
        text = '''{"type":"system","subtype":"init"}
{"type":"system","subtype":"thinking_tokens","estimated_tokens":5}
{"type":"assistant","message":{"content":[{"type":"thinking","thinking":"Check."}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","id":"a","name":"Bash","input":{"command":null}}]}}
{"type":"user","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"a","is_error":true}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","id":"b","name":"Bash","input":{"command":"python3 -m unittest"}}]}}
{"type":"user","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"b"}]}}
{"type":"result","subtype":"success","is_error":false,"modelUsage":{"local":{"inputTokens":7}}}
'''
        with tempfile.TemporaryDirectory() as tmp:
            top = Path(tmp)
            (top / 'shell').touch()
            self.assertTrue(hosts.tested(text))
            self.assertEqual(hosts.agent_host.receipt('claude', 'local', text, top, True)['errors'], [])
            with self.assertRaises(ValueError):
                hosts.tested(text + '{"type":')

    def test_claude_tool_search_off_both_ways(self):
        case = hosts.every_task.SUITE['spelling']
        for job in records(DEV)[6:8]:
            env = {}
            with patch.object(hosts.agent_host, 'setup', return_value=(env, None, case['prompt'])), \
                    patch.object(hosts, 'endpoint', return_value=nullcontext('http://127.0.0.1:10/v1')), \
                    patch.object(hosts.agent_host, 'command', return_value=[]), \
                    patch.object(hosts.agent_host, 'isolation', return_value=[]), patch.object(hosts, 'leftovers'), \
                    patch.object(relay, 'grade', return_value=dict(failed=[], broken=[])), \
                    patch.object(hosts, 'run_host', return_value=Mock(returncode=1, stdout=b'')) as run:
                hosts.relay_trial(job, 10, case)
            self.assertEqual(run.call_args.args[2]['ENABLE_TOOL_SEARCH'], 'false')

    def test_event_boundaries(self):
        # A status string is not an assistant message. Only LF separates JSON records.
        text = '{"type":"system","message":"line\u2028break"}\n{"type":"agent_end"}'
        self.assertFalse(hosts.tested(text))
        self.assertEqual(len(list(hosts.hosted_check.events(text))), 2)
        with self.assertRaises(ValueError):
            hosts.tested(text + '\n{"type":"error"')

    def test_external_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for task in FINAL['tasks']:
                case = dict(prompt=task, base={}, reference={'app.py': 'x=1'}, checks={'x': 'from app import x'})
                path = root / (task + '.json')
                path.write_text(json.dumps(case))
            cases = relay.holdout(root)
            self.assertEqual(sorted(cases), FINAL['tasks'])
            for c in cases.values():
                c['base'] = c['old'] = {'existing.py': 'old', 'stable.py': 'old'}
                c['checks']['passing'] = 'pass'
            plan = dict(FINAL, digest=digest(cases))
            before = dict(failed=['x'], broken=['existing.py'])
            after = dict(failed=[], broken=[])
            with patch.object(hosts.every_task, 'grade', side_effect=[before, after] * 12):
                prepared = relay.prepare(plan, {k: v.copy() for k, v in cases.items()})
            self.assertEqual(prepared[task]['passing'], {'stable.py', 'passing'})
            with patch.object(hosts.every_task, 'grade', side_effect=[before, dict(after, broken=['existing.py'])]):
                with self.assertRaises(RuntimeError):
                    relay.prepare(plan, cases)
            cases[task]['reference']['app.py'] = 'x=2'
            with self.assertRaises(ValueError):
                relay.prepare(plan, cases)
            for update in (dict(checks={}), dict(base={'../file.py': ''}), dict(old={'missing.py': ''})):
                path.write_text(json.dumps(dict(case, **update)))
                with self.assertRaises(ValueError):
                    relay.holdout(root)
            path.unlink()
            with self.assertRaises(ValueError):
                relay.holdout(root)

    def test_task_privacy(self):
        self.assertFalse(cli.private_tasks(b'fixture@example.net'))
        self.assertTrue(cli.private_tasks(b'fixture@example.net fixture@example.net.invalid'))
        self.assertTrue(cli.private_tasks(b'fixture@another.test'))
        self.assertTrue(cli.private_tasks(b'-----BEGIN PRIVATE KEY-----'))

    def test_final_plan(self):
        data = io.BytesIO()
        with cli.tarfile.open(fileobj=data, mode='w:gz') as tar:
            tar.addfile(cli.tarfile.TarInfo('skills/forkwing/scripts/local.py'))
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'STORE', Path(tmp) / 'results'), \
                patch.object(cli, 'archive', return_value=('fixture', data.getvalue())), \
                patch.object(cli, 'push') as push, patch('builtins.print'), \
                patch('sys.argv', ['cloud', 'push', '--suite', 'relay-final', '--tasks', tmp, '--think', '64,0']):
            for task in FINAL['tasks']:
                case = dict(prompt=task, base={}, reference={'app.py': 'x=1'}, checks={'check': 'hidden'})
                (Path(tmp) / f'{task}.json').write_text(json.dumps(case))
            cli.main()
            _, _, plan, _, _, cases = push.call_args.args
            self.assertNotIn('hidden', json.dumps(plan))
            self.assertEqual(plan['digest'], digest(cases))
            self.assertEqual(cli.total(plan), 120)
            self.assertEqual(plan['think'], '64,0')
            rows = records(plan)
            self.assertTrue(all(r['think'] == '64,0' for r in rows))
            rows[1]['think'] = '32,0'
            with self.assertRaises(ValueError):
                relay.report(plan, rows, [])
            self.assertEqual(push.call_args.args[1].name, 'forkwing-relay-final-ornith')

    def test_bad_think(self):
        for suite, value in [('relay-dev', '8'), ('relay-final', '8,-1'), ('smoke', '8,0')]:
            with patch('sys.argv', ['cloud', 'plan', '--suite', suite, '--think', value]), \
                    patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
                cli.main()

    def test_meter(self):
        count = {}
        for data in [b'data: {"timings":{"prompt_n":20,"predicted_n":1}}', b'data: [DONE]',
                     b'{"timings":{"cache_n":45,"prompt_n":20,"predicted_n":5}}']:
            machine.meter(data, count)
        self.assertEqual(count, dict(read=20, written=5))
        body = dict(extra_params=dict(seed=0, other=42))
        machine.fixed_request(body, machine.WIRE['claude'], 3, 5)
        for params in (body, body['extra_params']):
            self.assertEqual((params['id_slot'], params['seed']), (3, 5))
        self.assertEqual(body['extra_params']['other'], 42)
        self.assertEqual(machine.wire_for('opencode1'), machine.WIRE['opencode'])

    def test_fragmented_stream(self):
        usage = []
        with patch.object(machine, 'ThreadingHTTPServer') as server, patch.object(machine.threading, 'Thread'), \
                patch.object(machine.http.client, 'HTTPConnection') as connect, \
                machine.proxy(17, 3, 'codex', 11, usage) as (_, calls):
            handler = server.call_args.args[1]
            body = json.dumps(dict(input='request', stream=True)).encode()
            client = Mock(headers={'Content-Length': str(len(body))}, path='/v1/responses',
                          rfile=io.BytesIO(body), wfile=io.BytesIO())
            reply = connect.return_value.getresponse.return_value
            reply.status = 200
            chunks = [b'event: response.completed\ndata: {"tim', b'ings":{"predicted_n":3,',
                      b'"prompt_n":16}}\n\n', b'']
            reply.read1.side_effect = chunks
            handler.do_POST(client)
            self.assertEqual(client.wfile.getvalue(), b''.join(chunks))
            self.assertEqual((calls, usage), ([200], [dict(read=16, written=3)]))
            sent = connect.return_value.request.call_args.args
            self.assertEqual(json.loads(sent[2])['extra_params']['id_slot'], 3)
            self.assertEqual(sent[3], {'Content-Type': 'application/json'})

    def test_server_message(self):
        for prefix in ('Unexpected item type', 'image input is not supported', 'Cannot determine type',
                       'Loading model', 'Failed to parse', 'parse error', 'No user query'):
            for quote in ('', '"', "'", '`', '“', '\n', '{'):
                data = json.dumps(dict(error=dict(message=prefix + ': ' + quote + 'request text')))
                self.assertEqual(machine.error_message(data), prefix)
        long = json.dumps(dict(message='request (40000 tokens) exceeds context: private'))
        self.assertEqual(machine.error_message(long), 'request (N tokens) exceeds')
        template = '\n---\nWhile executing at line 33 in source:\n...e %}\nError: Jinja Exception: Unexpected item type.'
        self.assertEqual(machine.error_message(json.dumps(dict(error=dict(message=template)))), 'Unexpected item type')
        for data in (b'raw text', b'{"content":"model reply"}', b'{"error":{"message":["file text"]}}',
                     b'{"message":"private request text"}', b'{"error":"unknown: parse error"}'):
            self.assertEqual(machine.error_message(data), 'unrecognized')

    def test_rejected_calls_both_ways(self):
        def trial(*_):
            handler = server.call_args.args[1]
            reply = connect.return_value.getresponse.return_value
            reply.status = 503
            reply.read.return_value = b'{"message":"Loading model: private"}'
            handler.do_GET(Mock(path='/props', wfile=io.BytesIO()))
            reply.read1.side_effect = [b'{"timings":{"prompt_n":20,"predicted_n":3}}', b'']
            for status in (200, 400, last):
                reply.status = status
                reply.read.return_value = b'{"error":{"message":"bad input: \'private\'"}}'
                client = Mock(headers={'Content-Length': '2'}, path=machine.wire_for(job['host']),
                              rfile=io.BytesIO(b'{}'), wfile=io.BytesIO())
                handler.do_POST(client)
                if status != 200:
                    self.assertEqual(client.wfile.getvalue(), reply.read.return_value)
            return dict(exit=0, errors=[], solved=True)
        with patch.object(machine, 'ThreadingHTTPServer') as server, patch.object(machine.threading, 'Thread'), \
                patch.object(machine.http.client, 'HTTPConnection') as connect, patch.object(machine, 'request'), \
                patch.object(hosts, 'relay_trial', trial):
            for job in kernel.schedule(DEV, [], RATE, 'kaggle/a')[0][:10]:
                for last in (422, 500):
                    row = kernel.execute(job, [(17, Mock(poll=lambda: None)), (18, Mock(poll=lambda: None))],
                                         Mock(), {'spelling': {}})
                    self.assertEqual(row['http'], [200, 400, last])
                    self.assertEqual(row['server_errors'], [dict(status=503, message='Loading model'),
                                     dict(status=400, message='unrecognized'), dict(status=last, message='unrecognized')])
                    self.assertEqual(row['turns'], 3)
                    self.assertEqual(row['interruption'], last == 500)
                    if last == 422:
                        self.assertEqual((row['read'], row['written'], row['uncounted']), (20, 3, 0))
                        self.assertTrue(row['solved'])

    def test_cancel_and_retry(self):
        live = dict(id=3, id_task=82, is_processing=True, n_prompt_tokens_processed=20,
                    n_prompt_tokens=150, next_token=[dict(n_decoded=7)])
        idle = dict(live, is_processing=False, n_prompt_tokens_processed=0,
                    n_prompt_tokens=152, next_token=[dict(n_decoded=0)])
        final = b'data: {"timings":{"prompt_n":4,"predicted_n":3}}\n\n'
        for host in ('pi', 'codex', 'claude'):
            usage = []
            with patch.object(machine, 'ThreadingHTTPServer') as server, patch.object(machine.threading, 'Thread'), \
                    patch.object(machine.http.client, 'HTTPConnection') as connect, \
                    patch.object(machine, 'request', side_effect=[[dict(id=0), s] for s in (live, live, idle, idle)]), \
                    machine.proxy(17, 3, host, 11, usage) as (_, calls):
                handler = server.call_args.args[1]
                body = b'{"stream":true}'
                reply = connect.return_value.getresponse.return_value
                reply.status = 200
                for i in range(3):
                    client = Mock(headers={'Content-Length': str(len(body))}, path=machine.WIRE[host],
                                  rfile=io.BytesIO(body))
                    if i != 1:
                        client.wfile.write.side_effect = BrokenPipeError()
                    reply.read1.side_effect = [b'data: {"type":"delta"}\n\n', final, b'']
                    handler.do_POST(client)
                self.assertEqual(calls, [200]*3)
                self.assertEqual(usage, [dict(read=20, written=9), dict(read=4, written=3), dict(read=4, written=3)])

    def test_judge_permissions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(hosts.os, 'chown') as change:
            top = Path(tmp)
            (top / 'project').mkdir()
            (top / 'project/check').write_text('private')
            hosts.prefix(top, True)
            for path in [top, *top.rglob('*')]:
                change.assert_any_call(path, -1, hosts.JUDGE)
                self.assertEqual(path.stat().st_mode & 0o777, 0o750 if path.is_dir() else 0o640)

    def test_project_and_hidden_commands(self):
        for ext in ('js', 'py'):
            path = 'tests/test_file.' + ext
            case = dict(reference={'app.' + ext: ''}, checks={'check': 'hidden'}, old={path: 'original'})
            commands = []

            def run(profile, work, env, cmd, timeout, capture, stdin):
                self.assertEqual((work / path).read_text(), 'original')
                commands.append((cmd, stdin))
                return Mock(returncode=0, stdout=b'' if cmd[-1] == path else b'passed')

            with patch.object(hosts.agent_host, 'guard', return_value=[]), \
                    patch.object(hosts.every_task, 'run_host', run):
                result = hosts.every_task.grade('case', {path: 'changed'}, case)
            (hidden, source), (old, test) = commands
            self.assertNotIn('hidden', ' '.join(hidden))
            self.assertIn(b'hidden', source)
            if ext == 'js':
                self.assertEqual(hidden[:2], ['node', '-e'])
                self.assertEqual(old, ['node', path])
                self.assertIsNone(test)
            else:
                self.assertEqual(hidden[1:], ['-ISB', '-'])
                self.assertEqual(old, hidden)
                self.assertIn(b'unittest.main(', test)
                self.assertIn(b'original', test)
            self.assertEqual(result, dict(failed=[], broken=[]))

    def test_grading(self):
        job = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0][0]
        case = dict(hosts.every_task.SUITE['spelling'], passing={'previously_ok', 'old'})
        def setup(top, name, way, fixture):
            self.assertEqual((name, way), ('pi', 'plain'))
            (top / 'project').mkdir()
            return {}, None, fixture['prompt']
        with patch.object(hosts.agent_host, 'setup', setup), patch.object(hosts.agent_host, 'command', return_value=[]), \
                patch.object(hosts.agent_host, 'isolation', return_value=[]), patch.object(hosts, 'leftovers'), \
                patch.object(hosts.every_task, 'grade') as grade, patch.object(hosts, 'run_host') as run:
            grade.return_value = dict(failed=[], broken=[])
            run.return_value = Mock(returncode=0, stdout=b'{"type":"agent_end"}')
            self.assertTrue(hosts.relay_trial(job, 99, case)['solved'])
            for bad in (b'{"type":"error"', b'[]', b'{}'):
                run.return_value.stdout = b'{"type":"tool","args":{"command":"pytest"}}\n' + bad + b'\n{"type":"agent_end"}'
                row = hosts.relay_trial(job, 99, case)
                self.assertFalse(row['solved'])
                self.assertIn('invalid receipt', row['errors'])
                self.assertEqual(row['broken'], [])
            run.return_value.stdout = b''
            self.assertFalse(hosts.relay_trial(job, 99, case)['solved'])
            run.return_value.stdout = b'{"type":"agent_end"}'
            grade.return_value = dict(failed=[], broken=['already_failing'])
            result = hosts.relay_trial(job, 99, case)
            self.assertFalse(result['solved'])
            self.assertEqual(result['broken'], [])
            self.assertEqual(result['failed'], ['already_failing'])
            grade.return_value = dict(failed=['previously_ok', 'other'], broken=['old'])
            result = hosts.relay_trial(job, 99, case)
            self.assertFalse(result['solved'])
            self.assertEqual(result['broken'], ['old', 'previously_ok'])
            def malformed(profile, work, *args, **kwargs):
                (work / 'forms.py').write_bytes(b'\xff')
                return Mock(returncode=0, stdout=b'{"type":"agent_end"}')
            run.side_effect = malformed
            row = dict(job, **hosts.relay_trial(job, 99, case))
            self.assertEqual(grade.call_args.args[1]['forms.py'], b'\xff')
            self.assertFalse(row['solved'])
            self.assertIn('invalid UTF-8', row['errors'])
            self.assertEqual(comparisons(DEV, [row, records(DEV)[1]])[1], [])
            run.side_effect = None
            run.return_value.stdout = b'{"type":"agent_end","part":"bad"}'
            self.assertIn('invalid receipt', hosts.relay_trial(job, 99, case)['errors'])
            partial = b'{"type":"tool","args":{"command":"pytest"}}\n{"type":"msg","text":"\xe2'
            run.side_effect = hosts.subprocess.TimeoutExpired('host', 1, output=partial)
            row = hosts.relay_trial(job, 99, case)
            self.assertTrue(row['tested'])
            self.assertFalse(row['solved'])
            self.assertNotIn('invalid receipt', row['errors'])
            run.side_effect = hosts.subprocess.TimeoutExpired('host', 1, output=partial + b'\n')
            self.assertIn('invalid receipt', hosts.relay_trial(job, 99, case)['errors'])

    def test_old_test_path_conflicts(self):
        old = {'folder.py': 'pass', 'link.py': 'assert False', 'tests.py/test_old.py': 'pass'}
        case = dict(reference={'app.py': ''}, checks={}, old=old, passing=set(old))

        def judge(profile, work, *args, **kwargs):
            self.assertEqual({k: (work / k).read_text() for k in old}, old)
            self.assertEqual((work / 'app.py').read_text(), 'changed')
            return Mock(returncode=int(b'assert False' in kwargs['stdin']), stdout=b'passed')

        with tempfile.TemporaryDirectory() as tmp, patch.object(hosts.agent_host, 'guard', return_value=[]), \
                patch.object(hosts.every_task, 'run_host', judge):
            root = Path(tmp)
            (root / 'app.py').write_text('changed')
            (root / 'folder.py').mkdir()
            (root / 'folder.py/extra.py').touch()
            (root / 'tests.py').touch()
            (root / 'link.py').symlink_to(root / 'app.py')
            files = hosts.hosted_check.sources(root)
            self.assertEqual(relay.grade('case', files, case), dict(failed=[], broken=['link.py']))

    def test_relay_process(self):
        proc = Mock(pid=123, stdout=io.BytesIO(b'{"url":"http://127.0.0.1:12","pid":123}\n{"requests":2}\n'))
        proc.poll.return_value = None
        job = dict(way='relay', standin=False, without='start', think='64,0')
        with tempfile.TemporaryDirectory() as tmp, patch.object(hosts, 'prefix', return_value=[]), \
                patch.object(hosts.select, 'select', return_value=([1], [], [])), \
                patch.object(hosts.shutil, 'copyfile'), patch.object(hosts.subprocess, 'Popen') as launch:
            launch.return_value.__enter__.return_value = proc
            with hosts.endpoint(dict(job, way='plain'), 10, Path(tmp), {}, 100) as url:
                self.assertEqual(url, 'http://127.0.0.1:10/v1')
            launch.assert_not_called()
            with patch.object(hosts.time, 'monotonic', return_value=7.5), \
                    hosts.endpoint(job, 10, Path(tmp), {}, 100) as url:
                self.assertEqual(url, 'http://127.0.0.1:12/v1')
            cmd = launch.call_args.args[0]
            self.assertEqual(cmd[2:5], ['serve', '--upstream', 'http://127.0.0.1:10'])
            self.assertEqual(float(cmd[cmd.index('--timeout') + 1]), 92.5)
            self.assertEqual(cmd[-4:], ['--without', 'start', '--think', '64,0'])
            self.assertEqual(hosts.SESSION.parts, {'requests': 2})
            proc.terminate.assert_called_once()

    def test_each_call_counts(self):
        def proxy(port, slot, host, seed, usage, server_errors):
            count = {}
            machine.meter(b'{"usage":{"input_tokens":23,"input_tokens_details":{"cached_tokens":18},"output_tokens":6}}', count)
            usage.extend([count, dict(read=8, written=9)])
            return nullcontext((10, [200, 200]))
        job = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0][1]
        with patch.object(machine, 'proxy', proxy), patch.object(machine, 'request') as reset, \
                patch.object(hosts, 'relay_trial', return_value=dict(exit=0, errors=[], solved=True)):
            row = kernel.execute(job, [(20, Mock(poll=lambda: None))], Mock(), {'spelling': {}})
        reset.assert_called_once_with(20, '/slots/0?action=erase', {})
        self.assertFalse(row['interruption'])
        self.assertEqual((row['turns'], row['read'], row['written']), (2, 13, 15))

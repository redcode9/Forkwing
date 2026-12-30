"""Offline checks for the local comparison. No sockets, hosts or credentials."""
from contextlib import nullcontext
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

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
        self.assertEqual(sorted(order[:8]), list(range(0, 16, 2)))
        self.assertEqual(sorted(order[8:]), list(range(1, 16, 2)))
        self.assertFalse(comparisons(DEV, restore(DEV, events))[1])
        partial = restore(DEV, events[:-1])
        self.assertEqual(len(comparisons(DEV, partial)[1]), 2)

    def test_interruption(self):
        rows = records()[:2]
        rows[0].update(exit='interrupted', solved=False)
        self.assertEqual(comparisons(FINAL, rows)[1], [0, 1])
        again = kernel.schedule(FINAL, rows, RATE, 'kaggle/b')[0][:2]
        self.assertEqual([j['index'] for j in again], [2, 3])
        second = [dict(j, exit='launch failed', solved=False) for j in again]
        self.assertEqual(comparisons(FINAL, rows + second), (second, []))
        with self.assertRaises(ValueError):
            comparisons(FINAL, rows + second + second)
        for code in ('timeout', 1):
            rows[0]['exit'] = code
            self.assertEqual(comparisons(FINAL, rows)[1], [])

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

    def test_project_and_hidden_commands(self):
        for ext in ('js', 'py'):
            path = 'tests/test_file.' + ext
            case = dict(reference={'app.' + ext: ''}, checks={'check': 'hidden'}, old={path: 'original'})
            commands = []

            def run(profile, work, env, cmd, timeout, capture):
                self.assertEqual((work / path).read_text(), 'original')
                commands.append(cmd)
                return Mock(returncode=0, stdout=b'' if cmd[-1] == path else b'passed')

            with patch.object(hosts.agent_host, 'guard', return_value=[]), \
                    patch.object(hosts.every_task, 'run_host', run):
                result = hosts.every_task.grade('case', {path: 'changed'}, case)
            hidden, old = commands
            self.assertIn('hidden', hidden[-1])
            if ext == 'js':
                self.assertEqual(hidden[:2], ['node', '-e'])
                self.assertEqual(old, ['node', path])
            else:
                self.assertEqual(hidden[1:3], ['-ISB', '-c'])
                self.assertEqual(old[:-1], hidden[:-1])
                self.assertIn('unittest.main(', old[-1])
                self.assertIn('original', old[-1])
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

    def test_relay_process(self):
        proc = Mock(pid=123, stdout=io.BytesIO(b'{"url":"http://127.0.0.1:12","pid":123}\n{"requests":2}\n'))
        proc.poll.return_value = None
        job = dict(way='relay', standin=False, without='start', think='64,0')
        with tempfile.TemporaryDirectory() as tmp, patch.object(hosts, 'prefix', return_value=[]), \
                patch.object(hosts.select, 'select', return_value=([1], [], [])), \
                patch.object(hosts.shutil, 'copyfile'), patch.object(hosts.subprocess, 'Popen') as launch:
            launch.return_value.__enter__.return_value = proc
            with hosts.endpoint(dict(job, way='plain'), 10, Path(tmp), {}) as url:
                self.assertEqual(url, 'http://127.0.0.1:10/v1')
            launch.assert_not_called()
            with hosts.endpoint(job, 10, Path(tmp), {}) as url:
                self.assertEqual(url, 'http://127.0.0.1:12/v1')
            cmd = launch.call_args.args[0]
            self.assertEqual(cmd[2:5], ['serve', '--upstream', 'http://127.0.0.1:10'])
            self.assertEqual(cmd[-4:], ['--without', 'start', '--think', '64,0'])
            self.assertEqual(hosts.SESSION.parts, {'requests': 2})
            proc.terminate.assert_called_once()

    def test_each_call_counts(self):
        def proxy(port, slot, host, seed, usage):
            usage.extend([dict(read=5, written=6), dict(read=8, written=9)])
            return nullcontext((10, [200, 200]))
        job = kernel.schedule(DEV, [], RATE, 'kaggle/a')[0][1]
        with patch.object(machine, 'proxy', proxy), patch.object(machine, 'request') as reset, \
                patch.object(hosts, 'relay_trial', return_value=dict(exit=0, errors=[], solved=True)):
            row = kernel.execute(job, [(20, Mock(poll=lambda: None))], Mock(), {'spelling': {}})
        reset.assert_called_once_with(20, '/slots/0?action=erase', {})
        self.assertEqual((row['turns'], row['read'], row['written']), (2, 13, 15))

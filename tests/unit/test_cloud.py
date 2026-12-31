"""No model, login or cloud allocation."""
import json, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from bench.cloud import __main__ as cli
from bench.cloud import kernel, machine, pack, restore, unpack

FAKE = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
exe, *args = sys.argv
root = Path(exe).parent
if Path(exe).name == 'colab':
    config = Path(args[1])
    slug = config.parent.name
    assert slug.startswith('forkwing-') and config.parent.parent == root
    assert args == ['--config', str(config), 'run', '-s', slug, '--gpu', 'T4', '--timeout', '0', 'run.py']
    if (root/'refuse').exists(): sys.exit(1)
    compile(Path('run.py').read_text(), 'run.py', 'exec')
    print('FW1 ' + (root/'line').read_text())
else:
    group, action, *args = args
    assert group == 'kernels'
    if '-p' in args: folder = Path(args[args.index('-p')+1])
    meta = root/'meta'
    if action == 'push':
        assert {p.name for p in folder.iterdir()} == {'run.py','kernel-metadata.json'}
        meta.write_text((folder/'kernel-metadata.json').read_text())
        row = json.loads(meta.read_text())
        assert row['is_private'] and row['id'].startswith('fixture/forkwing-')
        compile((folder/'run.py').read_text(), 'run.py', 'exec')
        print(row['id'])
    else:
        assert args[0] == json.loads(meta.read_text())['id']
        if action == 'pull': (folder/'kernel-metadata.json').write_text(meta.read_text())
        elif action == 'status': print('complete')
        elif action == 'logs': print('FW1 truncated')
        elif action == 'output': (folder/'records').write_text((root/'line').read_text() + '\\n' + (root/'next').read_text())
        else: sys.exit(1)
"""
PLAN = dict(suite='matrix', model='ornith')
RATE = dict(width=2, servers=1, seconds=100, write=32)


class Cloud(unittest.TestCase):
    def test_gpu_startup(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(machine.os.environ, PATH=tmp), \
                patch.object(machine, 'subprocess', wraps=machine.subprocess) as commands, \
                patch.object(machine, 'request') as request:
            root = Path(tmp)
            for name, script in {
                'llama-server': 'test "$1" = --list-devices && echo "devices $CUDA_VISIBLE_DEVICES"',
                'nvidia-smi': 'test "$*" = "--query-gpu=memory.used --format=csv,noheader,nounits -i $4" || exit 1\n'
                              'case "$4" in 0) echo "$FIRST";; 1) echo "$SECOND";; *) exit 1;; esac',
            }.items():
                exe = root / name
                exe.write_text('#!/bin/sh\n' + script)
                exe.chmod(0o700)
            commands.SubprocessError = cli.subprocess.SubprocessError
            commands.STDOUT = cli.subprocess.STDOUT
            proc = commands.Popen.return_value = Mock()
            proc.poll.return_value = None

            def start(model, cards, first, second=0):
                files = [root / Path(name).name for name, _ in machine.MODELS[model][1]]
                for file in files:
                    with file.open('wb') as out:
                        out.truncate(5 * 2**20)
                def reply(port, path, timeout=None):
                    machine.os.environ.update(FIRST=str(first + 10), SECOND=str(second))
                    return {'status': 'ok'} if path == '/health' else [{'n_ctx': 32768}]
                request.side_effect = reply
                machine.os.environ.update(FIRST='10', SECOND='0')
                with patch.object(machine, 'Path', side_effect=lambda name: root / Path(name).name), \
                        machine.servers(model, 1, cards) as engines:
                    self.assertEqual(len(engines), 1 if model == 'qwen' else cards)

            with self.assertRaisesRegex(ValueError, 'GPU 0 .*80%'):
                start('ornith', 1, 0)
            proc.kill.assert_called_once()
            proc.wait.assert_called_once()
            start('ornith', 1, 4)
            with self.assertRaisesRegex(ValueError, 'GPU 1 .*80%'):
                start('ornith', 2, 10, 3)
            start('ornith', 2, 4, 4)
            start('qwen', 2, 1, 3)  # only the first file belongs on the cards
            with self.assertRaisesRegex(ValueError, 'GPU 0,1 .*80%'):
                start('qwen', 2, 1, 2)
            with self.assertRaisesRegex(ValueError, 'nvidia-smi'):
                start('ornith', 2, 4, 'N/A')

    def test_clients(self):
        def invoke(action, target='colab', *args):
            with patch('sys.argv', ['cloud', action, '--suite', 'matrix', '--on', target, *args]):
                cli.main()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'owner', return_value='fixture'):
            root = Path(tmp)
            for name in ('colab', 'kaggle'):
                path = root / name
                path.write_text(FAKE)
                path.chmod(0o700)
            commit, data = cli.archive('HEAD', 'matrix', True)
            plan = dict(PLAN, commit=commit, archive=cli.hashlib.sha256(data).hexdigest())
            for i, (name, target) in enumerate([('line', 'colab'), ('next', 'kaggle')]):
                machine_id = f'{target}/forkwing-matrix-ornith-' + str(i)*16
                (root/name).write_text(pack(dict(seq=i, plan=plan, machine=machine_id, reserved=0)))
            with patch.multiple(cli, BIN=root, STORE=root), patch.object(cli, 'archive', return_value=(commit, data)), \
                    patch.object(cli.secrets, 'token_hex', side_effect=[c*16 for c in '012']):
                invoke('plan')
                invoke('push')
                invoke('status')
                invoke('pull')
                records = next(root.glob('*/records'))
                saved = records.read_text()
                records.write_text('')
                with self.assertRaisesRegex(SystemExit, 'full records'):
                    invoke('push', 'kaggle', '--resume')
                records.write_text(saved)
                invoke('push', 'kaggle', '--resume')
                invoke('pull', 'kaggle')
                (root/'refuse').touch()
                with self.assertRaisesRegex(SystemExit, 'refused'):
                    invoke('push', 'colab', '--resume')
                with self.assertRaisesRegex(SystemExit, 'full records'):
                    invoke('push', 'colab', '--resume')
                self.assertEqual(sorted(len(cli.events(p.parent)) for p in root.glob('*/records')), [1, 2, 2])
                meta = root/'meta'
                meta.write_text(json.dumps(dict(json.loads(meta.read_text()), is_private=False)))
                with self.assertRaises(ValueError):
                    cli.remote(next(root.glob('*-1111111111111111')))

    def test_kaggle_collection(self):
        slug = 'forkwing-matrix-ornith-' + 'a'*16
        line = pack(dict(seq=0, plan=PLAN, machine='kaggle/' + slug, reserved=0))
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'STORE', Path(tmp)), \
                patch.object(cli, 'remote', return_value=slug), patch.object(cli.time, 'sleep') as sleep:
            folder = Path(tmp) / slug
            folder.mkdir()
            (folder / 'records').touch()
            limited = cli.subprocess.CalledProcessError(1, 'status', output='429 Rate limited')
            log = json.dumps([dict(data='FW1 ' + line + '\n')])
            with patch.object(cli, 'kaggle', side_effect=['queued', limited, 'running', 'complete', '', log]) as run:
                cli.collect(folder, PLAN)
            self.assertEqual([c.args[0] for c in run.call_args_list], ['status']*4 + ['output', 'logs'])
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [30, 90, 30])
            self.assertEqual(cli.events(folder), [unpack(line)])
            (folder / 'records').write_text('')
            with patch.object(cli, 'kaggle', side_effect=['error', '', 'truncated']), \
                    self.assertRaisesRegex(SystemExit, 'full records'):
                cli.collect(folder, PLAN)

    def test_wave_report(self):
        plan = dict(PLAN, suite='weak')
        rate = dict(RATE, servers=2, width=3)
        waves = kernel.schedule(plan, [], rate, 'kaggle/a')
        mixed = waves[1][:3] + waves[-1][:3]
        for i, job in enumerate(mixed, 6):
            job['index'] = i
        events = [dict(clock=rate), dict(start=waves[0]), dict(start=mixed)]
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print') as output:
            folder = Path(tmp)
            (folder/'records').write_text(''.join(pack(dict(e, seq=i, machine='kaggle/a', plan=plan)) + '\n'
                                                  for i, e in enumerate(events)))
            cli.export(folder, plan)
            output.assert_any_call('Wave 1. One round [1].')
            output.assert_any_call('Wave 2. Mixed rounds [1, 2].')
            output.assert_any_call('No verdict. Report solves and tokens only.')

    def test_capacity(self):
        def sample(speed):
            return dict(read=200, write=speed)
        loads = {1: [sample(25)], 2: [sample(18)]*2, 4: [sample(10)]*3 + [sample(8)]}
        self.assertEqual(kernel.calibrate(loads, 600, 1, 2)['width'], 4)
        faster = {**loads, 2: [sample(25)]*2}
        self.assertEqual(kernel.calibrate(faster, 600, 1, 2)['width'], 2)
        loads[4][-1] = sample(7.99)
        self.assertEqual(kernel.calibrate(loads, 600, 1, 2)['width'], 2)
        with self.assertRaises(RuntimeError):
            kernel.calibrate(loads, 400, 1, 3)
        loads[3] = [sample(9)]*3
        self.assertEqual(kernel.calibrate(loads, 400, 1, 3)['seconds'], 865)

    def test_resume(self):
        wave = kernel.schedule(PLAN, [], RATE, 'colab/a')[0]
        events = []
        def save(**fields):
            events.append(unpack(pack(dict(plan=PLAN, seq=len(events), machine='colab/a', **fields))))
        def run(job, engines, barrier, output):
            barrier.wait(timeout=2)
            return dict(job, exit='timeout', solved=False, http=[200])
        save(clock=RATE)
        with patch.object(kernel, 'execute', run):
            kernel.dispatch([wave], [], 1, False, save, time.monotonic() + 60, None)
        for prefix in (events[:1], events[:-1], events):
            with self.assertRaisesRegex(SystemExit, 'full records'):
                cli.resume(PLAN, prefix, restore(PLAN, prefix), 'colab/a')
        self.assertCountEqual([r['exit'] for r in restore(PLAN, events[:-1])], ['timeout', 'interrupted'])
        rows = restore(PLAN, events)
        waves = kernel.schedule(PLAN, rows, dict(RATE, servers=2, width=4), 'kaggle/b')
        for w in waves:
            self.assertEqual(len({(r['gpu'], r['slot']) for r in w}), len(w))
        for host in machine.WIRE.keys() - {'driver'}:
            self.assertEqual([(r['task'], r['rep'], r['way']) for r in rows + sum(waves, []) if r['host'] == host],
                             list(kernel.every_agent.plan(False)))
        with self.assertRaises(ValueError):
            restore(PLAN, events + [dict(events[-1], seq=len(events))])
        with self.assertRaises(ValueError):
            restore(PLAN, events[:1] + [dict(events[1], start=wave[:1])])
        with self.assertRaises(ValueError):
            restore(PLAN, events[:2] + [dict(events[2], machine='kaggle/b')])
        with self.assertRaises(ValueError):
            unpack('bad.' + pack(events).split('.')[1])

    def test_retry_whole_group_once(self):
        wave = kernel.schedule(PLAN, [], RATE, 'colab/a')[0]
        rows = [dict(job, exit=0, http=[200], errors=[], solved=True) for job in wave]
        rows[1].update(exit='interrupted', solved=False)
        again = kernel.schedule(PLAN, rows, RATE, 'kaggle/b')[0]
        self.assertEqual([r['way'] for r in again], [r['way'] for r in wave])
        self.assertEqual([r['index'] for r in again], [2, 3])
        self.assertEqual({r['machine'] for r in again}, {'kaggle/b'})
        second = [dict(job, exit=0, http=[200], errors=[], solved=True) for job in again]
        for code in (0, 'launch failed'):
            second[0].update(exit=code, solved=code == 0)
            scored, pending = kernel.comparisons(PLAN, rows + second)
            self.assertEqual((scored, pending), (second, []))
            following = kernel.schedule(PLAN, rows + second, RATE, 'colab/c')[0]
            self.assertNotEqual(following[0]['host'], again[0]['host'])
        self.assertEqual(rows[1]['exit'], 'interrupted')
        with self.assertRaisesRegex(ValueError, 'unexpected retry'):
            kernel.comparisons(PLAN, rows + second + second)

    def test_final_pair(self):
        rows = [dict(job, exit=0, http=[200], errors=[], solved=True)
                for wave in kernel.schedule(PLAN, [], RATE, 'colab/a') for job in wave]
        rows[-1].update(http=[200, 503], solved=False)
        cli.resume(PLAN, [dict(machine='colab/a', reserved=120)], rows, 'colab/a')
        wave, = kernel.schedule(PLAN, rows, RATE, 'kaggle/b')
        self.assertEqual([r['order'] for r in wave], [118, 119])
        rows.extend(dict(r, exit='launch failed', solved=False) for r in wave)
        with self.assertRaisesRegex(SystemExit, 'complete'):
            cli.resume(PLAN, [dict(machine='kaggle/b', reserved=122)], rows, 'kaggle/b')
        self.assertEqual(kernel.schedule(PLAN, rows, RATE, 'colab/c'), [])

    def test_weak_rounds_and_verdict(self):
        from bench import local_compare
        plan = dict(PLAN, suite='weak')
        rate = dict(RATE, servers=2, width=3)
        rows = [dict(job, exit=0, calls=1, uncounted=0, http=[200], solved=False)
                for wave in kernel.schedule(plan, [], rate, 'kaggle/a') for job in wave]
        rows[0]['http'] = []
        waves = kernel.schedule(plan, rows[:6], rate, 'kaggle/b')
        self.assertEqual([r['order'] for w in waves for r in w], [0, 1, 2, *range(6, 48)])
        for wave in waves:
            self.assertEqual(len({j['rep'] for j in wave}), 1)
            self.assertEqual(len({(j['gpu'], j['slot']) for j in wave}), len(wave))
        rows[0]['http'] = [200]
        rows[-1]['http'] = []
        scored, retries = kernel.comparisons(plan, rows)
        verdict = kernel.report(plan, scored, local_compare, retries)['verdict']
        self.assertEqual((verdict['keep'], verdict['ship_off']), (None, None))
        rows.extend(dict(r, index=i, http=[200]) for i, r in enumerate(rows[-3:], 48))
        scored, retries = kernel.comparisons(plan, rows)
        verdict = kernel.report(plan, scored, local_compare, retries)['verdict']
        self.assertEqual((verdict['keep'], verdict['ship_off']), (False, False))

    def test_weak_failure(self):
        weak = dict(PLAN, suite='weak')
        rows = [dict(order=i, way=w, exit=0, calls=1, uncounted=0, http=[200], solved=True)
                for i, w in enumerate(('alone', 'off', 'driver'))]
        suite = Mock()
        suite.grade.side_effect = lambda rows: dict(keep=True, ship_off=True)
        for change in (dict(exit=1), dict(exit='interrupted'), dict(http=[]), dict(uncounted=1)):
            failed = [dict(rows[0], solved=False, **change), *rows[1:]]
            self.assertEqual(kernel.comparisons(weak, failed)[1], [0, 1, 2])
            verdict = kernel.report(weak, failed, suite)['verdict']
            self.assertIsNone(verdict['keep'])
            self.assertIsNone(verdict['ship_off'])
        rows[-1].update(exit=1, solved=False)  # A measured, incomplete driver attempt.
        self.assertEqual(kernel.comparisons(weak, rows)[1], [])
        self.assertTrue(kernel.report(weak, rows, suite)['verdict']['keep'])

    def test_cloud_scores(self):
        rows = [dict(r, solved=False, exit=0, errors=[], http=[200], usd=0, broken=[], loaded=False,
                     checked=False, tokens=100, seconds=100 if r['way'] == 'plain' else 75)
                for wave in kernel.schedule(PLAN, [], RATE, 'colab/a') for r in wave]
        def table():
            return '\n'.join(kernel.report(PLAN, rows, kernel.every_agent)['table'])
        self.assertNotIn('better', table())
        self.assertNotIn('Seconds', table())
        self.assertIn('never worse', table())
        for r in rows:
            if r['way'] != 'plain':
                r.update(seconds=200, solved=True)
        self.assertIn('better', table())
        for r in rows:
            if r['way'] == 'plain':
                r.update(http=[200, 503])
        self.assertNotIn('better', table())
        self.assertIn('unknown', table())
        for r in rows:
            if r['way'] != 'plain':
                r.update(tokens=111)
        self.assertIn('worse', table())
    def test_smoke(self):
        sessions = [dict(exit=0, errors=[], http=[200], solved=False) for _ in range(8)]
        smoke = kernel.report(dict(PLAN, suite='smoke'), sessions, None)
        self.assertEqual(smoke, dict(connected=8, solved=0))

    def test_wire_and_erase(self):
        class Echo(machine.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps([self.path, body]).encode())
        server = machine.ThreadingHTTPServer(('127.0.0.1', 0), Echo)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for host, path in machine.WIRE.items():
            with machine.proxy(server.server_port, 3, host) as (port, calls):
                self.assertEqual(machine.request(port, '/slots/0?action=erase', {'ignored': 'x' * 65536}),
                                 ['/slots/3?action=erase', {}])
                wire, body = machine.request(port, path, dict(model='other', id_slot=0))
                self.assertEqual((wire, body['model'], body['id_slot'], calls), (path, 'local', 3, [200]))

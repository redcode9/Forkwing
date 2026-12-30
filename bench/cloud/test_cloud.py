"""No model, login or cloud allocation."""
import json, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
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
        elif action == 'logs': print('FW1 ' + (root/'next').read_text())
        elif action == 'output': (folder/'records').write_text((root/'line').read_text() + '\\n' + (root/'next').read_text())
        else: sys.exit(1)
"""
PLAN = dict(suite='matrix', model='ornith')
RATE = dict(width=2, servers=1, seconds=100, write=32)


class Cloud(unittest.TestCase):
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
                (root/name).write_text(pack(dict(seq=i, plan=plan, machine=machine_id, clock=RATE)))
            with patch.multiple(cli, BIN=root, STORE=root), patch.object(cli, 'archive', return_value=(commit, data)), \
                    patch.object(cli.secrets, 'token_hex', side_effect=[c*16 for c in '012']):
                invoke('plan')
                invoke('push')
                invoke('status')
                invoke('pull')
                invoke('push', 'kaggle', '--resume')
                invoke('pull', 'kaggle')
                (root/'refuse').touch()
                with self.assertRaisesRegex(SystemExit, 'refused'):
                    invoke('push', 'colab', '--resume')
                self.assertEqual(sorted(len(cli.events(p.parent)) for p in root.glob('*/records')), [1, 2, 2])
                meta = root/'meta'
                meta.write_text(json.dumps(dict(json.loads(meta.read_text()), is_private=False)))
                with self.assertRaises(ValueError):
                    cli.remote(next(root.glob('*-1111111111111111')))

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
        rows = restore(PLAN, events[:-1])
        self.assertCountEqual([r['exit'] for r in rows], ['timeout', 'interrupted'])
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
                self.assertEqual(machine.request(port, '/slots/0?action=erase', {})[0], '/slots/3?action=erase')
                wire, body = machine.request(port, path, dict(model='other', id_slot=0))
                self.assertEqual((wire, body['model'], body['id_slot'], calls), (path, 'local', 3, [200]))

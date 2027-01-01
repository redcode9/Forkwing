"""Loopback rehearsal without llama.cpp, host installs, weights or credentials."""
import io
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

from bench import one_machine as one

SERVER = '''
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, os, sys
if '--list-devices' in sys.argv:
    print('MTL0: test')
    sys.exit()
def arg(flag):
    return sys.argv[sys.argv.index(flag) + 1]
assert (arg('-np'), arg('-c')) == ('1', '32768')
class Model(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or '{}')
        with open(__file__ + '.events', 'a') as log:
            print(json.dumps([os.getpid(), self.path, body]), file=log)
        result = {'/health': {'status': 'ok'}, '/slots': [{'n_ctx': 32768}],
                  '/props': {'model_path': 'test'}, '/slots/0?action=erase': {'id_slot': 0},
                  '/v1/chat/completions': {'timings': {'prompt_n': 5, 'predicted_n': 3}}}[self.path]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    do_POST = do_GET
HTTPServer(('127.0.0.1', int(arg('--port'))), Model).serve_forever()
'''

HOST = '''
from pathlib import Path
import json, sys, urllib.request
assert Path.home() == Path.cwd().parent / 'home'
marker = Path('../version')
for _ in range(2):
    data = json.dumps(dict(version=marker.read_text() if marker.exists() else 'plain')).encode()
    urllib.request.urlopen(sys.argv[1] + '/chat/completions', data, timeout=5).read()
print(json.dumps(dict(type='agent_end')))
'''


class OneMachine(unittest.TestCase):
    def test_plan(self):
        with patch.object(one.machine, 'servers') as start, patch('sys.stdout', io.StringIO()) as out:
            one.main(['plan'])
            start.assert_not_called()
        jobs = list(map(json.loads, out.getvalue().splitlines()))
        self.assertEqual(len(jobs), 48)
        self.assertEqual({j['task'] for j in jobs}, set(one.relay.DEV))
        self.assertEqual({j['host'] for j in jobs}, {'pi', 'opencode'})
        for i in range(0, 48, 3):
            triple = jobs[i:i+3]
            self.assertEqual({j['way'] for j in triple}, set(one.WAYS))
            self.assertEqual({j['seed'] for j in triple}, {one.relay.seed(jobs[i]['host'], jobs[i]['task'])})
            self.assertTrue(all(j['slot'] == 0 and j['rate']['seconds'] == 420 for j in triple))
            if i:
                self.assertNotEqual(jobs[i]['way'], jobs[i-3]['way'])

    def test_capacity(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(one.shutil, 'disk_usage') as disk, \
                patch.object(one, 'available', return_value=2**30):
            model = Path(tmp) / 'model'
            model.touch()
            disk.return_value.free = 4 * one.GIB
            with self.assertRaisesRegex(SystemExit, 'free'):
                one.capacity(model, model)
            disk.return_value.free = 10 * one.GIB
            with self.assertRaisesRegex(SystemExit, 'available'):
                one.capacity(model, model)

    def test_history_and_report(self):
        group = next(one.schedule())
        rows = [dict(job, relays={}, index=i, exit=0, solved=i != 1, seconds=2, read=5, written=3,
                     broken=['a', 'b'] if i == 1 else []) for i, job in enumerate(group)]
        self.assertEqual(one.history([group], rows[:2], {}), ([], 1))
        with self.assertRaises(ValueError):
            one.history([group], rows, {'relay': 'changed'})
        done, retries = one.history([group], rows, {})
        self.assertEqual(retries, 0)
        with patch('sys.stdout', io.StringIO()) as output:
            one.report(rows, done)
        self.assertIn('relay 1 0 1 2 2 5 3', output.getvalue())
        self.assertIn('relay-new 1 2 5 3 2 5 3', output.getvalue())

    def test_triple(self):
        group = next(one.schedule())
        case = dict(one.hosts.every_task.SUITE['spelling'], passing=set())
        def command(name, model, prompt, top, env, url):
            return [sys.executable, '-c', HOST, url]
        with tempfile.TemporaryDirectory() as tmp, patch.object(one, 'MAC', True), \
                patch.object(one, 'check_tools'), \
                patch.object(one.relay, 'prepare', return_value={'spelling': case}), \
                patch.object(one.kernel, 'warm_slots'), patch.object(one.hosts, 'leftovers') as sweep, \
                patch.object(one.agent_host, 'command', command), patch.object(one.agent_host, 'isolation', return_value=[]), \
                patch.object(one.hosts, 'prefix', return_value=[]), patch.object(one.agent_host, 'guard', return_value=[]), \
                patch.object(one.hosts.every_task, 'grade', return_value=dict(failed=[], broken=[])):
            root = Path(tmp)
            exe = root / 'server'
            exe.write_text('#!' + sys.executable + '\n' + SERVER)
            exe.chmod(0o700)
            source = Path('skills/forkwing/scripts/local.py').read_text()
            for way in one.WAYS[1:]:
                (root / way).mkdir()
                (root / way / 'local.py').write_text(f'open("version","w").write("{way}")\n' + source)
            args = one.argparse.Namespace(use='small', server=exe, model=exe, out=root/'runs', rg=None,
                                          relay_old=root/'relay', relay_new=root/'relay-new')
            rows = []
            with args.out.open('a') as log:
                with patch.object(one.kernel, 'execute', side_effect=lambda *a, **k: signal.raise_signal(signal.SIGTERM)), \
                        self.assertRaises(SystemExit):
                    one.run(args, [group], rows, log)
                self.assertEqual(rows[0]['exit'], 'interrupted')
                rows = list(map(json.loads, args.out.read_text().splitlines()))
                one.run(args, [group], rows, log)
                one.run(args, [group], rows, log)
            sweep.assert_not_called()
            self.assertEqual(rows, list(map(json.loads, args.out.read_text().splitlines())))
            self.assertEqual(len(rows), 4)
            self.assertTrue(all(r['solved'] and (r['read'], r['written']) == (10, 6) for r in rows[1:]))
            events = list(map(json.loads, (root / 'server.events').read_text().splitlines()))
            pids = {pid for pid, _, _ in events}
            self.assertEqual(len(pids), 2)
            for pid in pids:
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
            self.assertEqual(len({pid for pid, p, _ in events if p.startswith('/v1/')}), 1)
            calls = [(p, b) for _, p, b in events if p.startswith(('/slots/', '/v1/'))]
            self.assertEqual([p for p, _ in calls], ['/slots/0?action=erase', '/v1/chat/completions',
                                                    '/v1/chat/completions'] * 3)
            self.assertEqual([(b['version'], b['seed'], b['id_slot']) for p, b in calls if b],
                             [(w, group[0]['seed'], 0) for w in one.WAYS for _ in range(2)])

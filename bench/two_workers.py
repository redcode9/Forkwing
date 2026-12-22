"""Planner comparison and strict evidence checks for a two-worker experiment.

Only --native launches Codex with a local scripted provider.
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/forkwing/scripts'))
from core.engine import decide


def decisions():
    state = json.loads((ROOT / 'tests/fixtures/state.json').read_text())
    separate = decide(state, ROOT)
    shared_state = copy.deepcopy(state)
    for node in shared_state['plan']['nodes']:
        if node['id'] in ('api', 'ui'):
            node['writes'] = ['shared/export.py']
    shared = decide(shared_state, ROOT)
    return {'separate': separate, 'shared': shared}


def verify_native(decision, events, requests):
    """Check native JSON events and provider thread observations, not synthetic plans.

    requests is a sequence of observed thread-id headers. It must include the root
    and every spawned child; requests alone do not prove which task a child ran.
    """
    actions = decision['actions']
    starts = [e.get('thread_id') for e in events if e.get('type') == 'thread.started']
    if len(starts) != 1 or not starts[0]:
        raise ValueError('expected one root thread')
    root = starts[0]
    calls = [e.get('item', {}) for e in events if e.get('type') == 'item.completed'
             and e.get('item', {}).get('type') == 'collab_tool_call'
             and e.get('item', {}).get('tool') == 'spawn_agent']
    expected = sum(a['action'] == 'spawn' for a in actions)
    if len(calls) != expected:
        raise ValueError('spawn count mismatch')
    children = []
    for call in calls:
        ids = call.get('receiver_thread_ids')
        if (call.get('status') != 'completed' or call.get('sender_thread_id') != root
                or not isinstance(ids, list) or len(ids) != 1 or not ids[0]):
            raise ValueError('invalid spawn event')
        children.extend(ids)
    if root in children or len(set(children)) != len(children):
        raise ValueError('child identities are not distinct')
    if {root, *children} != set(requests):
        raise ValueError('provider threads do not match native events')
    return {'root': root, 'children': children, 'spawn_count': expected}



def run_native(executable, condition):
    """Run one bounded scripted Responses provider under the macOS sandbox."""
    import os
    import secrets
    import shutil
    import signal
    import subprocess
    import tempfile
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from bench.activation_sandbox import sandbox, MAX_REQUEST, parse_request
    from bench.child_lifecycle import function
    from bench.codex_local import stream

    if condition not in ('separate', 'shared'):
        raise ValueError('unknown condition')
    decision = decisions()[condition]
    tasks = [a['task'] for a in decision['actions'] if a['action'] == 'spawn']
    source = Path(executable).resolve(strict=True)
    if not source.is_file() or not os.access(source, os.X_OK):
        raise ValueError('native executable required')
    key = secrets.token_hex(24)
    route = '/' + secrets.token_hex(16) + '/v1'
    lock = threading.Lock()
    observed = {'root': None, 'requests': [], 'children': {}, 'errors': [], 'count': 0}

    class Endpoint(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def do_POST(self):
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if (self.path != route + '/responses' or
                        self.headers.get('Authorization') != 'Bearer ' + key or
                        not 0 < length <= MAX_REQUEST):
                    self.send_error(403)
                    return
                request = parse_request(self.rfile.read(length), length)
                thread_id = self.headers.get('thread-id')
                if not thread_id or request.get('model') != 'fixture':
                    raise ValueError('unexpected model or missing thread ID')
                with lock:
                    observed['count'] += 1
                    index = observed['count']
                    if index > 16:
                        raise ValueError('request limit exceeded')
                    observed['requests'].append(thread_id)
                    if observed['root'] is None:
                        observed['root'] = thread_id
                    root = observed['root']
                    if thread_id != root:
                        text = json.dumps(request.get('input', []))
                        matches = [task for task in tasks if 'fixture-task-' + task in text]
                        if len(matches) != 1:
                            raise ValueError('unidentified child task')
                        observed['children'][thread_id] = matches[0]
                        item = None
                    else:
                        outputs = {x.get('call_id'): x.get('output') for x in request.get('input', [])
                                   if x.get('type') == 'function_call_output'}
                        completed = sum('call_' + str(i + 1) in outputs for i in range(len(tasks)))
                        if completed < len(tasks):
                            task = tasks[completed]
                            item = function('spawn_agent', completed + 1, fork_context=False,
                                            message='fixture-task-' + task)
                        elif tasks and 'call_3' not in outputs:
                            ids = [json.loads(outputs['call_' + str(i + 1)])['agent_id']
                                   for i in range(len(tasks))]
                            item = function('wait_agent', 3, targets=ids, timeout_ms=10000)
                        else:
                            item = None
                payload = stream(index, 'fixture', item)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except Exception as exc:
                with lock:
                    observed['errors'].append(type(exc).__name__)
                try:
                    self.send_error(500)
                except OSError:
                    pass

    with tempfile.TemporaryDirectory(prefix='fw-two-') as tmp, ThreadingHTTPServer(('127.0.0.1', 0), Endpoint) as server:
        home = Path(tmp).resolve()
        binary = home / 'codex'
        shutil.copy2(source, binary)
        project = home / 'project'
        project.mkdir()
        port = server.server_address[1]
        env = {'PATH': '/usr/bin:/bin', 'HOME': str(home), 'CODEX_HOME': str(home),
               'TMPDIR': str(home), 'FIXTURE_KEY': key, 'NO_PROXY': '127.0.0.1'}
        (home / 'config.toml').write_text(f'''model = "fixture"
model_provider = "fixture"
[model_providers.fixture]
name = "Fixture"
base_url = "http://127.0.0.1:{port}{route}"
wire_api = "responses"
env_key = "FIXTURE_KEY"
request_max_retries = 0
stream_max_retries = 0
''')
        profile = sandbox(home, port, project, env)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            cmd = ['/usr/bin/sandbox-exec', '-p', profile, str(binary), 'exec', '--ephemeral',
                   '--json', '--skip-git-repo-check', '--sandbox', 'read-only', '--subagents',
                   'Run the local fixture.']
            with subprocess.Popen(cmd, cwd=project, env=env, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  start_new_session=True) as process:
                try:
                    stdout, _ = process.communicate(timeout=45)
                finally:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
        finally:
            server.shutdown()
            thread.join()
        if process.returncode or observed['errors']:
            raise RuntimeError(f"native run failed: exit={process.returncode}, errors={observed['errors']}")
        events = [json.loads(line) for line in stdout.splitlines()]
        evidence = verify_native(decision, events, observed['requests'])
        if set(observed['children']) != set(evidence['children']) or sorted(observed['children'].values()) != sorted(tasks):
            raise ValueError('child task observations do not match spawn events')
        return {'condition': condition, 'actions': decision['actions'], 'spawn_count': evidence['spawn_count'],
                'child_tasks': sorted(observed['children'].values()), 'request_count': observed['count']}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--native', metavar='PATH', help='opt in with a standalone Codex binary')
    args = parser.parse_args()
    print(json.dumps({c: run_native(args.native, c) for c in ('separate', 'shared')}
                     if args.native else decisions(), indent=2))

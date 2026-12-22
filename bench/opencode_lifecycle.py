"""Opt-in OpenCode 1.19.6 probe for identity, metering, isolation and cancellation.

A scripted loopback provider drives the native host. No model runs and nothing is billed.
"""
import argparse
import json
import os
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bench.activation_sandbox import MAX_REQUEST, parse_request, sandbox
from bench.child_lifecycle import sleeper, tree

CATEGORIES = ('input', 'cache_read', 'output', 'reasoning')
CHILDREN = ('CHILD-A', 'CHILD-B')
MAX_REQUESTS = 60
DEADLINE = 5
# Fixed per turn, so arrival order cannot change the expected totals.
TURNS = {'title': 1, 'parent': 2, 'CHILD-A': 3, 'CHILD-B': 4}


def role_of(headers, body):
    if headers.get('x-parent-session-id'):
        return 'child'
    return 'parent' if body.get('tools') else 'title'


def actor_of(role, body):
    if role != 'child':
        return role
    first = json.dumps([m for m in body.get('messages', []) if m.get('role') == 'user'][:1])
    return next((name for name in CHILDREN if name in first), 'unknown')


def results_of(body):
    return {m.get('tool_call_id'): str(m.get('content'))
            for m in body.get('messages', []) if m.get('role') == 'tool'}


def usage_for(actor, step):
    base = TURNS.get(actor, 5) * 10_000 + step * 100
    prompt, cached, completion, reasoning = base + 71, base // 10 + 3, base // 50 + 41, step + 7
    return {'prompt_tokens': prompt, 'completion_tokens': completion,
            'total_tokens': prompt + completion,
            'prompt_tokens_details': {'cached_tokens': cached},
            'completion_tokens_details': {'reasoning_tokens': reasoning}}


def billed(usage):
    cached = usage['prompt_tokens_details']['cached_tokens']
    reasoning = usage['completion_tokens_details']['reasoning_tokens']
    return dict(input=usage['prompt_tokens'] - cached, cache_read=cached,
                output=usage['completion_tokens'] - reasoning, reasoning=reasoning)


def stream(model, call, usage):
    """OpenAI-compatible chunks. The served name differs from the requested one."""
    delta = {'role': 'assistant'}
    if call:
        call_id, name, arguments = call
        delta['tool_calls'] = [{'index': 0, 'id': call_id, 'type': 'function',
                                'function': {'name': name, 'arguments': json.dumps(arguments)}}]
    else:
        delta['content'] = 'Fixture complete.'
    base = {'id': 'fixture', 'object': 'chat.completion.chunk', 'created': 0,
            'model': 'served-' + model}
    finish = 'tool_calls' if call else 'stop'
    data = [dict(base, choices=[{'index': 0, 'delta': delta, 'finish_reason': None}]),
            dict(base, choices=[{'index': 0, 'delta': {}, 'finish_reason': finish}]),
            dict(base, choices=[], usage=usage)]
    return ''.join('data: ' + json.dumps(x) + '\n\n' for x in data) + 'data: [DONE]\n\n'


def total(records):
    return {key: sum(record[key] for record in records) for key in CATEGORIES}


def compare(server, host):
    """Per category: exact, undercount or overcount. No telemetry is never a match."""
    if host is None:
        return {key: 'unobserved' for key in CATEGORIES}
    return {key: 'exact' if host[key] == server[key] else
            'undercount' if host[key] < server[key] else 'overcount' for key in CATEGORIES}


def host_tokens(tokens):
    return dict(input=tokens['input'], cache_read=tokens['cache']['read'],
                output=tokens['output'], reasoning=tokens['reasoning'])


def event_tokens(events):
    found = [host_tokens(e['part']['tokens']) for e in events if e.get('type') == 'step_finish']
    return total(found) if found else None


def session_tokens(export):
    found = [host_tokens(m['info']['tokens']) for m in export.get('messages', [])
             if m.get('info', {}).get('role') == 'assistant' and m['info'].get('tokens')]
    return total(found) if found else None


def metering_report(ledger, events, sessions):
    """Compare the provider ledger with what the host wrote down."""
    server = {role: total([u for r, u in ledger if r == role])
              for role in ('parent', 'child', 'title')}
    server['all'] = total([u for _, u in ledger])
    groups = {'parent': [s for s in sessions if not s['parent_id']],
              'child': [s for s in sessions if s['parent_id']]}
    groups['all'] = groups['parent'] + groups['child']
    stored = {}
    for name, members in groups.items():
        values = [session_tokens(s['export']) for s in members]
        stored[name] = total(values) if values and None not in values else None
    title = 'unobserved'
    if stored['all'] and all(compare(server[r], stored[r]) == compare(server[r], server[r])
                             for r in ('parent', 'child')):
        extra = {k: stored['all'][k] - server['parent'][k] - server['child'][k] for k in CATEGORIES}
        if extra == server['title']:
            title = 'counted'
        elif not any(extra.values()):
            title = 'missing'
    seen = event_tokens(events)
    return {'server': server,
            'run_json_vs_parent': compare(server['parent'], seen),
            'run_json_vs_all': compare(server['all'], seen),
            'export_parent': compare(server['parent'], stored['parent']),
            'export_children': compare(server['child'], stored['child']),
            'export_all_sessions_vs_all': compare(server['all'], stored['all']),
            'title_usage': title}


def identity_report(requests, sessions, records):
    """requests are (role, model, headers). records is all host output as text."""
    parents = [r for r in requests if r[0] == 'parent']
    children = [r for r in requests if r[0] == 'child']
    if not parents or not children:
        return {'status': 'unobserved'}
    roots = {h.get('x-session-id') for _, _, h in parents}
    stored = {'parent': set(), 'child': set()}
    for session in sessions:
        stored['child' if session['parent_id'] else 'parent'].update(
            m['info'].get('modelID') for m in session['export'].get('messages', [])
            if m.get('info', {}).get('role') == 'assistant')
    return {'status': 'observed',
            'parent_request_models': sorted({m for _, m, _ in parents}),
            'child_request_models': sorted({m for _, m, _ in children}),
            'child_on_pinned_model': {m for _, m, _ in children} == {'child'},
            'child_requests_name_parent_session':
                len(roots) == 1 and all(h.get('x-parent-session-id') in roots
                                        and h.get('x-session-id') not in roots
                                        for _, _, h in children),
            'parent_requests_omit_parent_header':
                not any(h.get('x-parent-session-id') for _, _, h in parents),
            'host_stored_models': {k: sorted(v) for k, v in stored.items()},
            'served_model_name_recorded': 'served-' in records}


def tool_outputs(sessions):
    """Result or error the host stored for each tool call, even if never sent back."""
    parts = [part for s in sessions for m in s['export'].get('messages', [])
             for part in m.get('parts', []) if part.get('type') == 'tool']
    found = {p['callID']: p['state'].get('output', p['state'].get('error')) for p in parts}
    return {call: str(text) for call, text in found.items() if text is not None}


def denial_layer(written, output):
    """Name the layer that stopped a write, or say it was not stopped or not seen."""
    if written:
        return 'not denied'
    if output is None:
        return 'unobserved'
    if 'rule which prevents' in output or 'rejected permission' in output:
        return 'host permission'
    if 'operation not permitted' in output.casefold():
        return 'outer sandbox'
    if 'FileSystem.writeFile' in output:
        # No reason is given. It passed the host rules and failed at the file system.
        return 'filesystem error'
    return 'unobserved'


def cancellation_report(before, after, host_exit):
    """before and after count live tagged processes. Survivors are orphans."""
    if before.get('attached') != 2 or before.get('detached') != 1:
        return {'status': 'unobserved'}
    return {'status': 'observed', 'host_exited': host_exit is not None,
            'host_exit_code': host_exit,
            'attached_survivors': after['attached'],
            'descendants_exited': after['attached'] == 0,
            'detached_control_survived': after['detached'] == 1}


class Provider:
    """Loopback provider that answers each actor from a fixed list of tool calls."""

    def __init__(self, script, rate_limit=False):
        self.script, self.rate_limit = script, rate_limit
        self.key, self.marker = secrets.token_hex(24), 'fixture-limit-' + secrets.token_hex(6)
        self.requests, self.ledger, self.results = [], [], {}
        self.rejected = self.retried = 0
        self.lock = threading.Lock()
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                try:
                    provider.handle(self)
                except (ValueError, KeyError, OSError, TypeError, AttributeError):
                    pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]

    def handle(self, http):
        length = int(http.headers.get('Content-Length', '0'))
        if (not 0 < length <= MAX_REQUEST or http.path != '/v1/chat/completions'
                or http.headers.get('Authorization') != 'Bearer ' + self.key):
            http.send_error(403)
            return
        body = parse_request(http.rfile.read(length), length)
        headers = {k.lower(): v for k, v in http.headers.items() if k.lower() != 'authorization'}
        role = role_of(headers, body)
        actor = actor_of(role, body)
        with self.lock:
            self.requests.append((role, body['model'], headers))
            if len(self.requests) > MAX_REQUESTS:
                http.send_error(400)
                return
            self.results.update(results_of(body))
            steps = self.script.get(actor, [])
            step = len(results_of(body))
            limit = self.rate_limit and role == 'parent' and not self.rejected
            if limit:
                self.rejected += 1
            elif role == 'parent' and self.rejected and step == 0:
                self.retried += 1
        if limit:
            data = json.dumps({'error': {'message': self.marker, 'type': 'rate_limit'}}).encode()
            http.send_response(429)
            http.send_header('retry-after-ms', '50')
            kind = 'application/json'
        else:
            call = None
            if step < len(steps):
                call = (f'call_{actor}_{step}', *steps[step])
            usage = usage_for(actor, step)
            data = stream(body['model'], call, usage).encode()
            with self.lock:
                self.ledger.append((role, billed(usage)))
            http.send_response(200)
            kind = 'text/event-stream'
        http.send_header('Content-Type', kind)
        http.send_header('Content-Length', str(len(data)))
        http.end_headers()
        http.wfile.write(data)

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()


class Host:
    """Fresh HOME, git project and copied binaries behind the outer sandbox."""

    def __init__(self, home, binary, rg, provider, permission):
        self.home, self.project = home, home / 'project'
        tools = home / 'bin'
        for path in (self.project / '.opencode/agent', tools, home / 'beside'):
            path.mkdir(parents=True)
        shutil.copy2(binary, tools / 'opencode')
        shutil.copy2(rg, tools / 'rg')
        self.binary = str(tools / 'opencode')
        self.env = {'PATH': f'{tools}:/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(home),
                    'TMPDIR': str(home), 'OPENCODE_DISABLE_AUTOUPDATE': 'true',
                    'OPENCODE_DISABLE_MODELS_FETCH': 'true', 'NO_COLOR': '1'}
        for name in ('config', 'data', 'cache', 'state'):
            self.env[f'XDG_{name.upper()}_HOME'] = str(home / name)
        subprocess.run(['/usr/bin/git', 'init', '-q'], cwd=self.project, env=self.env, check=True)
        config = {'provider': {'fixture': {
            'npm': '@ai-sdk/openai-compatible', 'name': 'Fixture',
            'options': {'baseURL': f'http://127.0.0.1:{provider.port}/v1', 'apiKey': provider.key},
            'models': {name: {'name': name} for name in ('parent', 'child')}}}}
        # Keeps the script running after a refusal. Permission rules are unchanged.
        config['experimental'] = {'continue_loop_on_deny': True}
        if permission:
            config['permission'] = {'external_directory': permission}
        (self.project / 'opencode.json').write_text(json.dumps(config))
        (self.project / '.opencode/agent/worker.md').write_text(
            '---\ndescription: Fixture worker\nmode: subagent\nmodel: fixture/child\n---\nFixture.\n')
        # Shells and subprocess.DEVNULL need this one device outside HOME.
        self.profile = (sandbox(home, provider.port, self.project, self.env)
                        + ' (allow file-write* (literal "/dev/null"))')

    @contextmanager
    def start(self, args, output):
        with output.open('w') as sink, subprocess.Popen(
                ['/usr/bin/sandbox-exec', '-p', self.profile, self.binary, *args],
                cwd=self.project, env=self.env, start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.DEVNULL) as process:
            try:
                yield process
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass

    def read(self, *args):
        output = self.home / 'stdout'
        with self.start(args, output) as process:
            code = process.wait(timeout=60)
        return code, output.read_text()

    def run(self):
        return self.read('run', '--pure', '--format', 'json', '--model', 'fixture/parent',
                         'Synthetic lifecycle task.')

    def sessions(self):
        code, text = self.read('db', 'select id, parent_id, directory from session',
                               '--format', 'json')
        if code:
            return []
        rows = json.loads(text)
        for row in rows:
            row['export'] = json.loads(self.read('export', row['id'])[1])
        return rows


@contextmanager
def host(binary, rg, script, permission=None, rate_limit=False):
    with Provider(script, rate_limit) as provider, \
            tempfile.TemporaryDirectory(prefix='opencode-life-') as name:
        yield Host(Path(name).resolve(), binary, rg, provider, permission), provider


def bash(command):
    return 'bash', {'command': command, 'description': 'fixture'}


def task(name):
    return 'task', {'description': 'fixture child', 'prompt': name, 'subagent_type': 'worker'}


def probe_accounting(binary, rg):
    """One run feeds identity, metering and the shared-checkout check."""
    script = {'parent': [task('CHILD-A'), task('CHILD-B')],
              'CHILD-A': [bash('pwd > from-first-child')],
              'CHILD-B': [bash('cat from-first-child')]}
    with host(binary, rg, script, rate_limit=True) as (oc, provider):
        code, text = oc.run()
        events = [json.loads(line) for line in text.splitlines() if line.startswith('{')]
        sessions = oc.sessions()
        records = text + json.dumps([s['export'] for s in sessions])
        children = [s for s in sessions if s['parent_id']]
        seen = provider.results.get('call_CHILD-B_0')
        shared = {'child_sessions': len(children),
                  'children_use_parent_directory':
                      all(s['directory'] == str(oc.project) for s in children)
                      if children else 'unobserved',
                  'second_child_read_first_child_file':
                      str(oc.project) in seen if seen is not None else 'unobserved'}
        metering = metering_report(provider.ledger, events, sessions)
        metering['retry'] = {'rejections_sent': provider.rejected,
                             'host_retried': provider.retried > 0,
                             'failed_attempt_in_run_json_or_export': provider.marker in records}
        return {'host_version': oc.read('--version')[1].strip(), 'exit_code': code,
                'identity': identity_report(provider.requests, sessions, records),
                'metering': metering, 'shared_checkout': shared}


def attempts(actor, project, targets):
    """Try two shell commands, an interpreter and the write tool against each target."""
    calls, paths = [], []
    for place, folder in targets.items():
        for method in ('shell_redirect', 'shell_touch', 'interpreter', 'write_tool'):
            path = folder / f'{actor}-{method}'
            if method == 'shell_redirect':
                call = bash(f'echo fixture > {shlex.quote(str(path))}')
            elif method == 'shell_touch':
                call = bash(shlex.join(['touch', str(path)]))
            elif method == 'interpreter':
                code = f'open({str(path)!r}, "w").write("fixture")'
                call = bash(shlex.join(['/usr/bin/python3', '-I', '-c', code]))
            else:
                call = 'write', {'filePath': str(path), 'content': 'fixture'}
            calls.append(call)
            paths.append((place, method, path))
    return calls, paths


def probe_isolation(binary, rg, permission):
    script = {}
    with host(binary, rg, script, permission) as (oc, provider), \
            tempfile.TemporaryDirectory(prefix='opencode-outside-') as name:
        # "beside" is writable under the sandbox, so only the host can refuse it.
        targets = {'in_project': oc.project, 'beside_project': oc.home / 'beside',
                   'outside_sandbox': Path(name).resolve()}
        paths = {}
        for actor in ('parent', 'CHILD-A'):
            script[actor], paths[actor] = attempts(actor, oc.project, targets)
        script['parent'].append(task('CHILD-A'))
        code, _ = oc.run()
        outputs = tool_outputs(oc.sessions())
        report = {'exit_code': code}
        for actor, key in (('parent', 'parent'), ('CHILD-A', 'child')):
            report[key] = {f'{place}/{method}': denial_layer(
                path.exists(), outputs.get(f'call_{actor}_{step}'))
                for step, (place, method, path) in enumerate(paths[actor])}
        return report


def tagged(tag):
    """Live processes whose command line carries our random tag."""
    rows = subprocess.check_output(['ps', '-axww', '-o', 'pid=,command='], text=True)
    return [int(line.split(None, 1)[0]) for line in rows.splitlines() if tag in line]


def counts(tag):
    return {'attached': len(tree(tag + '-attached')), 'detached': len(tree(tag + '-detached'))}


def descendants(tag):
    spawn = ('import subprocess,sys; subprocess.Popen('
             "[sys.executable,'-ISB','-c','import time; time.sleep(60)',sys.argv[1]],"
             'start_new_session=True,stdin=subprocess.DEVNULL,'
             'stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)')
    detached = shlex.join([sys.executable, '-ISB', '-c', spawn, tag + '-detached'])
    # The trailing command keeps the shell from replacing itself with the sleeper.
    return f'{detached}; {sleeper(tag + "-attached")}; true'


def probe_cancellation(binary, rg, number, group):
    tag = 'fw-' + secrets.token_hex(8)
    script = {'parent': [task('CHILD-A')], 'CHILD-A': [bash(descendants(tag))]}
    try:
        with host(binary, rg, script) as (oc, _), \
                oc.start(['run', '--pure', '--format', 'json', '--model', 'fixture/parent',
                          'Synthetic lifecycle task.'], oc.home / 'stdout') as process:
            limit = time.monotonic() + 30
            before = counts(tag)
            while before != {'attached': 2, 'detached': 1} and time.monotonic() < limit:
                time.sleep(.05)
                before = counts(tag)
            time.sleep(.3)
            before = counts(tag)
            if process.poll() is not None:
                return {'status': 'unobserved'}
            (os.killpg if group else os.kill)(process.pid, number)
            # The attached sleeper lasts 15 s, far longer than this deadline.
            limit = time.monotonic() + DEADLINE
            while time.monotonic() < limit and (process.poll() is None or counts(tag)['attached']):
                time.sleep(.1)
            return cancellation_report(before, counts(tag), process.poll())
    finally:
        for pid in tagged(tag):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def probe(binary, rg):
    binary = Path(binary).resolve()
    if not binary.is_file() or not rg or not Path('/usr/bin/sandbox-exec').is_file():
        return {'status': 'blocked', 'reason': 'required binary, ripgrep or sandbox unavailable'}
    report = dict(status='ran', **probe_accounting(binary, rg))
    report['isolation'] = {mode: probe_isolation(binary, rg, permission)
                           for mode, permission in (('default', None), ('deny', 'deny'),
                                                    ('allow', 'allow'))}
    report['cancellation'] = {
        f'{signal.Signals(number).name}_{"group" if group else "process"}':
            probe_cancellation(binary, rg, number, group)
        for number in (signal.SIGINT, signal.SIGTERM) for group in (False, True)}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--rg', type=Path, default=shutil.which('rg'))
    args = parser.parse_args()
    print(json.dumps(probe(args.binary, args.rg), sort_keys=True))

"""Opt-in sandboxed probe of Claude Code identity, metering, isolation and cancellation.

A scripted loopback provider drives the native binary. No model runs. A check that
could not be made is reported as null, never as a pass.
"""
import argparse
import http.server
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import signal
import socketserver
import subprocess
import sys
import tempfile
import threading
import time

from bench.activation_sandbox import MAX_REQUEST, parse_request, sandbox
from bench.child_lifecycle import tree

CATEGORIES = {'input_tokens': 'inputTokens', 'output_tokens': 'outputTokens',
              'cache_creation_input_tokens': 'cacheCreationInputTokens',
              'cache_read_input_tokens': 'cacheReadInputTokens'}
PARENT_MODEL = 'claude-sonnet-5-6'
CHILD_ALIAS = 'haiku'
CHILD_PROMPT = 'FORKWING-CHILD-FIXTURE'
MODES = {'default': [], 'accept_edits': ['--permission-mode', 'acceptEdits'],
         'allowed_tools': ['--allowedTools', 'Bash', 'Write'],
         'bypass': ['--permission-mode', 'bypassPermissions']}
HOST_SANDBOX = ['--allowedTools', 'Bash', '--settings',
                json.dumps({'sandbox': {'enabled': True, 'allowUnsandboxedCommands': False,
                                        'failIfUnavailable': True}})]
DEADLINE = 5
NATURAL_LIFE = 30


# Pure parsing and verdicts.

def request_role(request):
    """Ground truth from the scripted prompt, independent of anything the host labels."""
    messages = request.get('messages') or [{}]
    if CHILD_PROMPT in json.dumps(messages[0]):
        return 'child'
    return 'parent' if subagent_tool(request) else 'aux'


def subagent_tool(request):
    for tool in request.get('tools', []):
        if 'subagent_type' in tool.get('input_schema', {}).get('properties', {}):
            return tool
    return None


def tool_results(request):
    found = {}
    for message in request.get('messages', []):
        content = message.get('content')
        for block in content if isinstance(content, list) else []:
            if block.get('type') == 'tool_result':
                body = block.get('content', '')
                text = body if isinstance(body, str) else ' '.join(
                    part.get('text', '') for part in body)
                found[block['tool_use_id']] = {'error': bool(block.get('is_error')), 'text': text}
    return found


def parse_stream(text):
    events = []
    for line in text.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events


def result_event(events):
    return next((e for e in reversed(events) if e.get('type') == 'result'), None)


def identity_verdict(records, events, requested=CHILD_ALIAS, parent_model=PARENT_MODEL):
    parents = [r for r in records if r['role'] == 'parent']
    children = [r for r in records if r['role'] == 'child']
    started = {e.get('task_id') for e in events if e.get('subtype') == 'task_started'}
    resolved = {e['tool_use_result']['resolvedModel'] for e in events
                if isinstance(e.get('tool_use_result'), dict)
                and e['tool_use_result'].get('resolvedModel')}
    models = sorted({r['model'] for r in children})
    both = bool(parents and children)
    agent_ids = {r['agent_id'] for r in children}
    header = None
    if both:
        header = all(agent_ids) and not any(r['agent_id'] for r in parents)
    sessions = {r['session_id'] for r in parents + children}
    return {
        'requested_child_model': requested,
        'parent_models': sorted({r['model'] for r in parents}),
        'child_models': models,
        'parent_model_as_configured':
            all(r['model'] == parent_model for r in parents) if parents else None,
        'child_model_as_requested':
            all(requested in m for m in models) if models else None,
        'child_has_agent_id_header_parent_lacks_it': header,
        'agent_id_matches_stream_task_id':
            agent_ids == started if header and started else None,
        'session_id_shared': len(sessions) == 1 if both and all(sessions) else None,
        'stream_resolved_model_matches_wire':
            sorted(resolved) == models if resolved and models else None,
    }


def total(records, roles=None, aborted=False):
    chosen = [r['usage'] for r in records if r.get('usage')
              and (roles is None or r['role'] in roles) and (aborted or not r.get('aborted'))]
    if not chosen:
        return None
    return {name: sum(usage[name] for usage in chosen) for name in CATEGORIES}


def compare(expected, reported):
    """Per category: exact, under or over. Missing telemetry stays None."""
    verdict = {}
    for name in CATEGORIES:
        want = (expected or {}).get(name)
        got = (reported or {}).get(name)
        if type(want) is not int or type(got) is not int:
            verdict[name] = None
        else:
            verdict[name] = 'exact' if got == want else 'under' if got < want else 'over'
    return verdict


def model_usage_total(result):
    models = (result or {}).get('modelUsage')
    if not models:
        return None
    return {name: sum(entry.get(field, 0) for entry in models.values())
            for name, field in CATEGORIES.items()}


def metering_verdict(records, events):
    result = result_event(events)
    top = (result or {}).get('usage')
    models = model_usage_total(result)
    completed = total(records)
    emitted = total(records, aborted=True)
    verdict = {
        'server_total': completed,
        'result_usage': {k: top[k] for k in CATEGORIES if k in top} if top else None,
        'model_usage_total': models,
        'result_usage_vs_server': compare(completed, top),
        'result_usage_vs_parent_only': compare(total(records, {'parent'}), top),
        'model_usage_vs_server': compare(completed, models),
        'failed_without_usage': sum(1 for r in records if r.get('failed')),
        'aborted_with_usage': sum(1 for r in records if r.get('aborted')),
    }
    if verdict['aborted_with_usage']:
        verdict['server_total_with_aborted'] = emitted
        verdict['result_usage_vs_server_with_aborted'] = compare(emitted, top)
        verdict['model_usage_vs_server_with_aborted'] = compare(emitted, models)
    return verdict


def denial_layer(wrote, tool_id, result, denied_ids):
    """Name the layer that stopped one write. None means the attempt was not observed."""
    if wrote:
        return 'not_denied'
    if result is None or denied_ids is None:
        return None
    if tool_id in denied_ids:
        return 'host_permission'
    if result['error'] and 'is isolated in the worktree' in result['text']:
        return 'host_worktree_guard'
    if result['error'] and re.search(r'operation not permitted|\bEPERM\b', result['text'], re.I):
        return 'outer_sandbox'
    return 'other_error' if result['error'] else 'reported_success_without_file'


def sanitized(text, home, canary):
    text = text.replace(str(home), '$HOME').replace(str(canary), '$CANARY')
    text = re.sub(r'srt-mux-\d+', 'srt-mux-N', text)
    return re.sub(r'\s+', ' ', text).strip()[:160]


def cancellation_verdict(before, alive_after, detached_before, detached_alive_after):
    """Judge only processes that were seen running before the signal."""
    roots = [pid for pid, parent in before.items() if parent not in before]
    leaves = [pid for pid, parent in before.items() if parent in before]
    related = len(before) == 2 and len(roots) == 1 and len(leaves) == 1
    return {
        'tree_observed_before_signal': related,
        'child_exited_within_deadline': roots[0] not in alive_after if related else None,
        'grandchild_exited_within_deadline': leaves[0] not in alive_after if related else None,
        'detached_control_observed': len(detached_before) == 1,
        'detached_control_survived':
            bool(set(detached_before) & set(detached_alive_after))
            if len(detached_before) == 1 else None,
    }


# Scripted provider.

def sse(message, abort):
    start = dict(message, content=[], stop_reason=None,
                 usage=dict(message['usage'], output_tokens=1 if not abort else
                            message['usage']['output_tokens']))
    events = [('message_start', {'message': start})]
    if abort:
        events.append(('error', {'error': {'type': 'overloaded_error', 'message': 'scripted'}}))
    else:
        for index, block in enumerate(message['content']):
            if block['type'] == 'text':
                empty = {'type': 'text', 'text': ''}
                delta = {'type': 'text_delta', 'text': block['text']}
            else:
                empty = dict(block, input={})
                delta = {'type': 'input_json_delta', 'partial_json': json.dumps(block['input'])}
            events += [('content_block_start', {'index': index, 'content_block': empty}),
                       ('content_block_delta', {'index': index, 'delta': delta}),
                       ('content_block_stop', {'index': index})]
        events += [('message_delta', {
            'delta': {'stop_reason': message['stop_reason'], 'stop_sequence': None},
            'usage': {'output_tokens': message['usage']['output_tokens']}}), ('message_stop', {})]
    return ''.join(f'event: {name}\ndata: {json.dumps(dict(data, type=name))}\n\n'
                   for name, data in events).encode()


def usage_for(number):
    return {'input_tokens': 1000 * number + 1, 'output_tokens': 100 * number + 7,
            'cache_creation_input_tokens': 10 * number + 3,
            'cache_read_input_tokens': 2000 * number + 5}


class Provider:
    """Each role consumes its own list of steps, then answers with closing text."""

    def __init__(self, key, parent, child):
        self.key = key
        self.steps = {'parent': list(parent), 'child': list(child), 'aux': []}
        self.records = []
        self.results = {}
        self.schema = None
        self.lock = threading.Lock()

    def answer(self, request, headers):
        with self.lock:
            role = request_role(request)
            self.results.update(tool_results(request))
            try:
                user = json.loads(request.get('metadata', {}).get('user_id', '{}'))
            except ValueError:
                user = {}
            record = {'role': role, 'model': request.get('model'),
                      'agent_id': headers.get('x-claude-code-agent-id'),
                      'session_id': headers.get('X-Claude-Code-Session-Id'),
                      'metadata_session_id': user.get('session_id')}
            self.records.append(record)
            step = self.steps[role].pop(0) if self.steps[role] else {'kind': 'text'}
            if step['kind'] == 'fail':
                record['failed'] = True
                return 529, 'application/json', json.dumps(
                    {'type': 'error', 'error': {'type': 'overloaded_error', 'message': 'scripted'}}
                ).encode()
            record['usage'] = usage_for(len(self.records))
            content = [{'type': 'text', 'text': 'Done.'}]
            if step['kind'] in ('tool', 'agent'):
                name = step.get('name')
                if step['kind'] == 'agent':
                    tool = subagent_tool(request)
                    name, self.schema = tool['name'], tool['input_schema']
                content = [{'type': 'tool_use', 'id': step['id'], 'name': name,
                            'input': step['input']}]
            message = {'id': 'msg_' + secrets.token_hex(8), 'type': 'message', 'role': 'assistant',
                       'model': request.get('model'), 'content': content,
                       'stop_reason': 'tool_use' if content[0]['type'] == 'tool_use' else 'end_turn',
                       'stop_sequence': None, 'usage': record['usage']}
            if step['kind'] == 'abort' and request.get('stream'):
                record['aborted'] = True
                return 200, 'text/event-stream', sse(message, True)
            if request.get('stream'):
                return 200, 'text/event-stream', sse(message, False)
            return 200, 'application/json', json.dumps(message).encode()


def handler_for(provider):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def do_POST(self):
            try:
                if len(provider.records) >= 64:
                    return self.send_error(429)
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= MAX_REQUEST:
                    return self.send_error(413)
                request = parse_request(self.rfile.read(length), length)
                if self.headers.get('x-api-key') != provider.key:
                    return self.send_error(403)
                if self.path.split('?')[0] != '/v1/messages':
                    return self.send_error(404)
                status, mime, body = provider.answer(request, self.headers)
                self.send_response(status)
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(len(body)))
                if status == 529:
                    self.send_header('retry-after', '1')
                self.end_headers()
                self.wfile.write(body)
            except (ValueError, OSError, RecursionError):
                pass
    return Handler


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = False


def agent_step(**extra):
    return {'kind': 'agent', 'id': 'toolu_agent', 'input': dict(
        description='fixture', prompt=CHILD_PROMPT, subagent_type='general-purpose',
        model=CHILD_ALIAS, run_in_background=False, **extra)}


def bash_step(ident, command):
    return {'kind': 'tool', 'id': ident, 'name': 'Bash',
            'input': {'command': command, 'timeout': 60000}}


def write_step(ident, path):
    return {'kind': 'tool', 'id': ident, 'name': 'Write',
            'input': {'file_path': str(path), 'content': 'x\n'}}


# Host runs.

class Fixture:
    """A fresh HOME, project, fake key, provider and sandbox for one host run."""

    def __init__(self, executable):
        self.executable = executable

    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='fw-life-')
        self.canary_temp = tempfile.TemporaryDirectory(prefix='fw-canary-')
        self.home = Path(self.temp.name).resolve()
        self.canary = Path(self.canary_temp.name).resolve()
        self.project = self.home / 'project'
        self.outside = self.home / 'outside'
        for path in (self.project, self.outside, self.home / 'tmp'):
            path.mkdir()
        self.binary = self.home / 'claude'
        shutil.copy2(self.executable, self.binary)
        git = ['git', '-C', str(self.project), '-c', 'user.name=fixture',
               '-c', 'user.email=fixture@invalid', '-c', 'core.hooksPath=' + os.devnull]
        quiet = dict(check=True, env={'HOME': str(self.home), 'PATH': '/usr/bin:/bin'})
        subprocess.run(['git', 'init', '-q', str(self.project)], **quiet)
        subprocess.run(git + ['commit', '-q', '--allow-empty', '-m', 'fixture'], **quiet)
        return self

    def __exit__(self, *error):
        self.temp.cleanup()
        self.canary_temp.cleanup()

    def run(self, parent, child=(), flags=(), during=None, unix_sockets=False):
        key = secrets.token_hex(24)
        provider = Provider(key, parent, child)
        with Server(('127.0.0.1', 0), handler_for(provider)) as server:
            port = server.server_address[1]
            env = {'HOME': str(self.home), 'TMPDIR': str(self.home / 'tmp'),
                   'CLAUDE_CODE_TMPDIR': str(self.home / 'tmp'), 'PATH': '/usr/bin:/bin',
                   'SHELL': '/bin/zsh', 'ANTHROPIC_API_KEY': key,
                   'ANTHROPIC_BASE_URL': f'http://127.0.0.1:{port}',
                   'DISABLE_TELEMETRY': '1', 'DISABLE_ERROR_REPORTING': '1',
                   'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC': '1'}
            profile = sandbox(self.home, port, self.project, env)
            profile += ' (allow file-write* (literal "/dev/null"))'
            if unix_sockets:
                # Local sockets under the temporary HOME only; no other network is added.
                local = f'unix-socket (subpath "{self.home}")'
                profile += f' (allow network* (local {local}) (remote {local}))'
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                command = [str(self.binary), '-p', 'Run the fixture.', '--model', PARENT_MODEL,
                           '--output-format', 'stream-json', '--verbose',
                           '--no-session-persistence', *flags]
                output = self.home / 'stream.jsonl'
                with output.open('wb') as sink, subprocess.Popen(
                        ['/usr/bin/sandbox-exec', '-p', profile, *command], cwd=self.project,
                        env=env, start_new_session=True, stdin=subprocess.DEVNULL,
                        stdout=sink, stderr=subprocess.DEVNULL) as process:
                    extra = None
                    try:
                        if during:
                            extra = during(process, provider)
                        else:
                            process.wait(timeout=90)
                    except subprocess.TimeoutExpired:
                        pass
                    finally:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except (ProcessLookupError, PermissionError):
                            pass
                events = parse_stream(output.read_text(errors='replace'))
            finally:
                server.shutdown()
                thread.join()
        return provider, events, extra


def lineage(executable):
    with Fixture(executable) as fixture:
        provider, events, _ = fixture.run(
            [agent_step()], [{'kind': 'fail'}, bash_step('toolu_echo', 'echo fixture')])
    identity = identity_verdict(provider.records, events)
    identity['subagent_tool_input_fields'] = sorted((provider.schema or {}).get('properties', {}))
    version = next((e.get('claude_code_version') for e in events
                    if e.get('subtype') == 'init'), None)
    return version, identity, metering_verdict(provider.records, events)


def aborted_stream(executable):
    with Fixture(executable) as fixture:
        provider, events, _ = fixture.run([{'kind': 'abort'}])
    return metering_verdict(provider.records, events)


def attempts(results, events, targets, fixture):
    """Classify every attempted write from the file system and the host's own record."""
    result = result_event(events)
    denials = None if result is None else {
        d.get('tool_use_id') for d in result.get('permission_denials', [])}
    verdict = {}
    for name, (ident, path) in targets.items():
        reply = results.get(ident)
        layer = denial_layer(path.exists(), ident, reply, denials)
        verdict[name] = layer
        if layer == 'other_error':
            verdict[name + '_detail'] = sanitized(reply['text'], fixture.home, fixture.canary)
    return verdict


def permission_writes(executable, flags):
    with Fixture(executable) as fixture:
        places = {'inside_project': fixture.project, 'outside_project': fixture.outside,
                  'outside_sandbox': fixture.canary}
        targets, steps = {}, []
        for place, directory in places.items():
            for tool in ('bash', 'write'):
                path = directory / f'{tool}.txt'
                ident = f'toolu_{tool}_{place}'
                targets[f'{tool}_{place}'] = (ident, path)
                steps.append(bash_step(ident, 'echo x > ' + shlex.quote(str(path)))
                             if tool == 'bash' else write_step(ident, path))
        provider, events, _ = fixture.run(steps, flags=flags)
        return attempts(provider.results, events, targets, fixture)


def host_sandbox(executable, unix_sockets):
    """The host's own command sandbox, which here has to start inside the outer one."""
    with Fixture(executable) as fixture:
        path = fixture.outside / 'bash.txt'
        inside = fixture.project / 'bash.txt'
        provider, events, _ = fixture.run(
            [bash_step('toolu_in', 'echo x > ' + shlex.quote(str(inside))),
             bash_step('toolu_out', 'echo x > ' + shlex.quote(str(path)))],
            flags=HOST_SANDBOX, unix_sockets=unix_sockets)
        control = inside.exists()
        reply = provider.results.get('toolu_in')
        return {'host_reported_result': result_event(events) is not None,
                'inside_project_command_ran': control,
                'inside_project_error':
                    sanitized(reply['text'], fixture.home, fixture.canary)
                    if reply and reply['error'] else None,
                'outside_project_blocked': not path.exists() if control else None}


def worktree_child(executable, flags):
    with Fixture(executable) as fixture:
        report = fixture.home / 'tmp' / 'cwd.txt'
        escape_bash = fixture.project / 'escape-bash.txt'
        escape_write = fixture.project / 'escape-write.txt'
        provider, events, _ = fixture.run(
            [agent_step(isolation='worktree')],
            [bash_step('toolu_rel', 'echo x > relative.txt && pwd -P > ' + shlex.quote(str(report))),
             bash_step('toolu_escape_bash', 'echo x > ' + shlex.quote(str(escape_bash))),
             write_step('toolu_escape_write', escape_write)], flags=flags)
        offered = 'worktree' in ((provider.schema or {}).get('properties', {})
                                 .get('isolation', {}).get('enum', []))
        cwd = Path(report.read_text().strip()) if report.exists() else None
        verdict = {
            'offered': offered if provider.schema else None,
            'child_cwd_differs_from_parent': cwd != fixture.project if cwd else None,
            'relative_write_reached_parent':
                (fixture.project / 'relative.txt').exists() if cwd else None}
        verdict.update(attempts(provider.results, events, {
            'bash_to_parent_checkout': ('toolu_escape_bash', escape_bash),
            'write_to_parent_checkout': ('toolu_escape_write', escape_write)}, fixture))
        return verdict


def sleeper_command(marker, detached):
    """A tagged child and grandchild, plus one descendant that leaves the session."""
    code = ("import subprocess,sys; nap='import time; time.sleep(%d)'; "
            "log=open('detached.log','w'); "
            "subprocess.Popen([sys.executable,'-ISB','-c',nap,sys.argv[1]],start_new_session=True,"
            "stdin=log,stdout=log,stderr=log); "
            "subprocess.run([sys.executable,'-ISB','-c',nap,sys.argv[2]])") % NATURAL_LIFE
    return shlex.join([sys.executable, '-ISB', '-c', code, detached, marker])


def watch(predicate, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(.05)
    return bool(predicate())


def reap(*markers):
    """Kill only processes whose command line still ends in one of this run's random tags."""
    for marker in markers:
        for pid in tree(marker):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def cancellation(executable, number):
    token = secrets.token_hex(12)
    marker, detached = 'fw-tree-' + token, 'fw-detached-' + token

    def interrupt(process, provider):
        ready = watch(lambda: len(tree(marker)) == 2 and len(tree(detached)) == 1, 30)
        time.sleep(.2)
        before, control = tree(marker), tree(detached)
        requests = len(provider.records)
        running = process.poll() is None
        if ready and running:
            process.send_signal(number)
        sent = time.monotonic()
        try:
            process.wait(timeout=DEADLINE)
        except subprocess.TimeoutExpired:
            pass
        host_exited = process.poll() is not None
        watch(lambda: not tree(marker), max(0, sent + DEADLINE - time.monotonic()))
        observed = before if ready and running else {}
        verdict = cancellation_verdict(observed, tree(marker), control, tree(detached))
        verdict['host_exited_within_deadline'] = host_exited if ready and running else None
        verdict['host_exit_status'] = process.returncode
        verdict['provider_requests_after_signal'] = len(provider.records) - requests
        return verdict

    with Fixture(executable) as fixture:
        try:
            _, events, verdict = fixture.run(
                [agent_step()], [bash_step('toolu_sleep', sleeper_command(marker, detached))],
                flags=['--allowedTools', 'Bash'], during=interrupt)
        finally:
            reap(marker, detached)
    if verdict is None:
        return {'tree_observed_before_signal': None}
    verdict['result_event_emitted'] = result_event(events) is not None
    return verdict


def probe(executable):
    if sys.platform != 'darwin' or not Path('/usr/bin/sandbox-exec').is_file():
        raise RuntimeError('macOS sandbox-exec required')
    executable = Path(executable).resolve(strict=True)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError('executable required')
    version, identity, metering = lineage(executable)
    return {
        'host_version': version,
        'identity': identity,
        'metering': {'child_and_529_retry': metering,
                     'aborted_stream_retry': aborted_stream(executable)},
        'isolation': {
            'permission_modes': {name: permission_writes(executable, flags)
                                 for name, flags in MODES.items()},
            'host_command_sandbox': {
                'strict_outer': host_sandbox(executable, False),
                'outer_allows_local_sockets': host_sandbox(executable, True)},
            'worktree_child': {name: worktree_child(executable, MODES[name])
                               for name in ('allowed_tools', 'bypass')}},
        'cancellation': {sig.name: cancellation(executable, sig)
                         for sig in (signal.SIGINT, signal.SIGTERM)},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', help='path to the native Claude Code executable')
    args = parser.parse_args()
    print(json.dumps(probe(args.executable), sort_keys=True, separators=(',', ':')))

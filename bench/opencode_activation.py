"""Opt-in OpenCode activation probe with a bounded synthetic loopback provider."""
import argparse
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from bench.activation_sandbox import MAX_REQUEST, parse_request, run_host, sandbox

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'Use only for software work. Preserve local changes and follow the host and project rules.'


def skill_result(request):
    return any(
        message.get('role') == 'tool' and message.get('tool_call_id') == 'call_fixture'
        and MARKER in str(message.get('content'))
        for message in request.get('messages', [])
    )


def response_chunks(request, call_skill):
    """Produce OpenAI-compatible streaming chunks for a declared skill tool."""
    tools = request.get('tools', [])
    names = [t.get('function', {}).get('name') for t in tools if t.get('type') == 'function']
    tool = next((name for name in names if isinstance(name, str) and name.lower() == 'skill'), None)
    delta = {'role': 'assistant'}
    if call_skill and tool:
        delta['tool_calls'] = [{'index': 0, 'id': 'call_fixture', 'type': 'function',
                                'function': {'name': tool, 'arguments': '{"name":"forkwing"}'}}]
        finish = 'tool_calls'
    else:
        delta['content'] = 'Fixture complete.'
        finish = 'stop'
    def chunk(delta, reason):
        return {'id': 'fixture', 'object': 'chat.completion.chunk', 'created': 0, 'model': 'fixture',
                'choices': [{'index': 0, 'delta': delta, 'finish_reason': reason}]}
    data = [chunk(delta, None), chunk({}, finish)]
    return tool is not None, ''.join('data: ' + json.dumps(x) + '\n\n' for x in data) + 'data: [DONE]\n\n'


def probe(binary):
    binary = Path(binary).resolve()
    if not binary.is_file() or not shutil.which('rg') or not Path('/usr/bin/sandbox-exec').is_file():
        return {'status': 'blocked', 'reason': 'required binary or sandbox unavailable'}
    state = {'requests': 0, 'skill_content_seen': False, 'skill_tool_declared': False, 'tool_requested': False}
    lock = threading.Lock()
    key = secrets.token_hex(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def setup(self):
            self.request.settimeout(2)
            super().setup()

        def do_POST(self):
            with lock:
                if state['requests'] >= 5:
                    self.send_error(429)
                    return
                state['requests'] += 1
                number = state['requests']
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= MAX_REQUEST:
                    self.send_error(413)
                    return
                if self.headers.get('Authorization') != 'Bearer ' + key or self.path != '/v1/chat/completions':
                    self.send_error(403)
                    return
                request = parse_request(self.rfile.read(length), length)
                with lock:
                    state['skill_content_seen'] |= state['tool_requested'] and skill_result(request)
                    declared, stream = response_chunks(request, not state['tool_requested'])
                    state['skill_tool_declared'] |= declared
                    state['tool_requested'] |= declared
                data = stream.encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                if number == 5:
                    threading.Thread(target=server.shutdown, daemon=True).start()
            except (ValueError, KeyError, OSError, TypeError, AttributeError, RecursionError):
                pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix='opencode-probe-') as name:
            home = Path(name).resolve()
            project = home / 'project'
            project.mkdir()
            copied = home / 'bin' / 'opencode'
            copied.parent.mkdir()
            shutil.copy2(binary, copied)
            shutil.copy2(shutil.which("rg"), copied.parent / "rg")
            shutil.copytree(ROOT / 'skills/forkwing', project / '.opencode/skills/forkwing',
                            ignore=shutil.ignore_patterns('__pycache__'))
            port = server.server_address[1]
            config = {'provider': {'fixture': {'npm': '@ai-sdk/openai-compatible', 'name': 'Fixture',
                      'options': {'baseURL': f'http://127.0.0.1:{port}/v1', 'apiKey': key},
                      'models': {'fixture': {'name': 'Fixture'}}}}}
            (project / 'opencode.json').write_text(json.dumps(config))
            env = {'PATH': str(copied.parent) + ':/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(home), 'TMPDIR': str(home),
                   'XDG_CONFIG_HOME': str(home / 'config'), 'XDG_DATA_HOME': str(home / 'data'),
                   'XDG_CACHE_HOME': str(home / 'cache'), 'OPENCODE_DISABLE_AUTOUPDATE': 'true',
                   'OPENCODE_DISABLE_MODELS_FETCH': 'true', 'NO_COLOR': '1'}
            profile = sandbox(home, port, project, env)
            try:
                args = [str(copied), 'run', '--pure', '--model', 'fixture/fixture',
                        'Use the forkwing skill for this synthetic task.']
                state['exit_code'] = run_host(profile, project, env, args, 20)
                reason = 'completed' if state['exit_code'] == 0 else 'host exited with error'
            except subprocess.TimeoutExpired:
                reason = 'host timed out'
            return {'status': 'observed' if reason == 'completed' and state['skill_content_seen'] and state['tool_requested'] else 'blocked',
                    'reason': reason, **state}
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    print(json.dumps(probe(parser.parse_args().binary)))

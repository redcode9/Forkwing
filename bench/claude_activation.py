"""Optional sandboxed Claude Code activation probe with a scripted loopback server."""
import argparse
import http.server
import json
import os
from pathlib import Path
import secrets
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading

from bench.activation_sandbox import MAX_REQUEST, parse_request, run_host, sandbox

ROOT = Path(__file__).resolve().parents[1]


def markers(value):
    metadata = False
    body = False
    def inspect(item):
        nonlocal metadata, body
        if isinstance(item, dict):
            if str(item.get('name', '')).lower() == 'forkwing' and isinstance(item.get('description'), str):
                metadata = True
            for child in item.values():
                inspect(child)
        elif isinstance(item, list):
            for child in item:
                inspect(child)
        elif isinstance(item, str):
            lower = item.lower()
            body |= '# forkwing' in lower and ('size and risk decide, not the number of files.' in lower
                                            or 'use only for software work.' in lower)
    inspect(value)
    return metadata, body


def probe(executable):
    if sys.platform != 'darwin' or not Path('/usr/bin/sandbox-exec').is_file():
        raise RuntimeError('macOS sandbox-exec required')
    executable = Path(executable).resolve(strict=True)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError('executable required')
    observed = {'request': False, 'metadata': False, 'content': False}
    request_count = 0
    key = secrets.token_hex(24)

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            self.request.settimeout(2)
            super().setup()

        def do_POST(self):
            nonlocal request_count
            request_count += 1
            if request_count > 64:
                self.send_error(429)
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= MAX_REQUEST:
                    self.send_error(413)
                    return
                request = parse_request(self.rfile.read(length), length)
                if self.headers.get('x-api-key') != key or not self.path.startswith('/v1/messages'):
                    self.send_error(403)
                    return
                metadata, content = markers(request.get('messages', []))
                observed['request'] = True
                observed['metadata'] |= metadata
                observed['content'] |= content
                message = {'id': 'msg_fixture', 'type': 'message', 'role': 'assistant', 'model': 'fixture',
                           'content': [{'type': 'text', 'text': 'Done.'}], 'stop_reason': 'end_turn',
                           'stop_sequence': None, 'usage': {'input_tokens': 1, 'output_tokens': 1}}
                if request.get('stream'):
                    events = [('message_start', {'type': 'message_start', 'message': dict(message, content=[], stop_reason=None)}),
                              ('content_block_start', {'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}}),
                              ('content_block_delta', {'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': 'Done.'}}),
                              ('content_block_stop', {'type': 'content_block_stop', 'index': 0}),
                              ('message_delta', {'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': 1}}),
                              ('message_stop', {'type': 'message_stop'})]
                    body = ''.join('event: ' + event + '\ndata: ' + json.dumps(data) + '\n\n' for event, data in events).encode()
                    mime = 'text/event-stream'
                else:
                    body = json.dumps(message).encode()
                    mime = 'application/json'
                self.send_response(200)
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (ValueError, OSError, RecursionError):
                pass

    class Server(socketserver.TCPServer):
        allow_reuse_address = False

    with tempfile.TemporaryDirectory(prefix='fw-claude-') as tmp, Server(('127.0.0.1', 0), Handler) as server:
        home = Path(tmp).resolve()
        binary = home / 'claude'
        shutil.copy2(executable, binary)
        project = home / 'project'
        target = project / '.claude/skills/forkwing'
        target.mkdir(parents=True)
        shutil.copy2(ROOT / 'skills/forkwing/SKILL.md', target / 'SKILL.md')
        port = server.server_address[1]
        env = {'HOME': str(home), 'TMPDIR': str(home), 'PATH': '/usr/bin:/bin',
               'ANTHROPIC_API_KEY': key,
               'ANTHROPIC_BASE_URL': f'http://127.0.0.1:{port}',
               'DISABLE_TELEMETRY': '1', 'DISABLE_ERROR_REPORTING': '1'}
        profile = sandbox(home, port, project, env)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            try:
                args = [str(binary), '-p', '/forkwing', '--no-session-persistence']
                observed['completed'] = run_host(profile, project, env, args, 30) == 0
            except subprocess.TimeoutExpired:
                observed['completed'] = False
        finally:
            server.shutdown()
            thread.join()
    return observed


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('executable', help='path to the native Claude Code executable')
    args = parser.parse_args()
    print(json.dumps(probe(args.executable), sort_keys=True))

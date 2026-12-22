"""Check offline whether Pi finds and loads an installed Forkwing. No model is used.

A loopback server plays the model and records what Pi sends. Usage:
python3.11 -m bench.pi_activation NODE PI_CLI_JS
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from bench.activation_sandbox import MAX_REQUEST, parse_request, run_host, sandbox
from bench.workflows import ROOT

BODY = 'Pick the lightest path that fits.'
LISTED = 'Coordinate software work that one straightforward session handles badly'
CASES = {
    'named': ('/skill:forkwing Say hello', '--approve', True),
    'read by the model': ('Say hello', '--approve', True),
    'project not trusted': ('Say hello', '--no-approve', True),
    'not installed': ('Say hello', '--approve', False),
}


def answer(read_path):
    delta, reason = dict(role='assistant', content='Done.'), 'stop'
    if read_path:
        call = dict(index=0, id='call_1', type='function',
                    function=dict(name='read', arguments=json.dumps(dict(path=read_path))))
        delta, reason = dict(role='assistant', tool_calls=[call]), 'tool_calls'
    parts = [dict(id='x', object='chat.completion.chunk', created=0, model='fixture',
                  choices=[dict(index=0, delta=d, finish_reason=r)]) for d, r in ((delta, None), ({}, reason))]
    return (''.join(f'data: {json.dumps(p)}\n\n' for p in parts) + 'data: [DONE]\n\n').encode()


def observe(requests):
    first, last = json.dumps(requests[0]), json.dumps(requests[-1])
    return dict(requests=len(requests), listed=LISTED in first, loaded_at_start=BODY in first, loaded=BODY in last)


def case(node, cli, prompt, trust, installed, read):
    requests = []
    with tempfile.TemporaryDirectory(prefix='fw-pi-') as name:
        home = Path(name).resolve()
        project = home / 'project'
        project.mkdir()
        env = dict(HOME=str(home), TMPDIR=str(home), PATH=f'{node.parent}:/usr/bin:/bin', PI_OFFLINE='1',
                   GIT_CONFIG_NOSYSTEM='1')
        subprocess.run(['git', 'init', '-q'], cwd=project, env=env, check=True)
        if installed:
            subprocess.run(['node', str(ROOT / 'bin/forkwing.mjs')], cwd=project, check=True, stdout=subprocess.DEVNULL)
        skill = project / '.agents/skills/forkwing/SKILL.md'

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                if length > MAX_REQUEST or len(requests) >= 4:
                    return self.send_error(429)
                requests.append(parse_request(self.rfile.read(length), length))
                body = answer(str(skill) if read and len(requests) == 1 else None)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            port = server.server_port
            config = home / 'agent'
            config.mkdir()
            (config / 'models.json').write_text(json.dumps(dict(providers=dict(fixture=dict(
                baseUrl=f'http://localhost:{port}/v1', api='openai-completions', apiKey='none',
                models=[dict(id='fixture')])))))
            command = [str(node), str(cli), '--print', '--offline', '--no-session', '--agent-dir', str(config),
                       '--model', 'fixture/fixture', trust, prompt]
            try:
                code = run_host(sandbox(home, port, project, env), project, env, command, 60)
            except subprocess.TimeoutExpired:
                code = 'timeout'
            server.shutdown()
        return dict(exit=code, **(observe(requests) if requests else dict(requests=0)))


def main():
    node, cli = (Path(p).resolve() for p in sys.argv[1:])
    version = subprocess.run([str(node), str(cli), '--version'], capture_output=True, text=True, env=dict(
        PATH=os.environ['PATH'], HOME=tempfile.gettempdir(), PI_OFFLINE='1'))
    print('Pi', (version.stdout + version.stderr).strip())
    for name, (prompt, trust, installed) in CASES.items():
        print(json.dumps(dict(case=name, **case(node, cli, prompt, trust, installed, name == 'read by the model'))))


if __name__ == '__main__':
    main()

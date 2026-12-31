"""Run one compared workflow on OpenCode behind a recording loopback provider."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import tempfile
import threading
import time

from bench.activation_sandbox import MAX_REQUEST, parse_request, run_host, sandbox
from bench.opencode_activation import response_chunks
from bench.workflows import ARMS, check, install, inventory, main_request

GIT = {'GIT_CONFIG_NOSYSTEM': '1', 'GIT_AUTHOR_DATE': '2026-01-01T00:00:00Z',
       'GIT_COMMITTER_DATE': '2026-01-01T00:00:00Z'}


def scripted(request):
    """Answer without a model or a tool call."""
    return 200, 'text/event-stream', response_chunks(request, False)[1].encode()


def handler(key, forward, calls, lock, limit, started):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            # A plugin may ask which engine answers here. Only a real server can say so.
            probe = getattr(forward, 'probe', None)
            if not probe or self.path != '/props':
                return self.send_error(404)
            status, mime, body = probe(self.path)
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def pass_on(self, call, status, mime, parts):
            """Send the answer while it is written. If the host hangs up, the model stops too."""
            call.update(status=status, body=b'')
            self.close_connection = True
            try:
                self.send_response(status)
                self.send_header('Content-Type', mime)
                self.send_header('Connection', 'close')
                self.end_headers()
                for part in parts:
                    call['body'] += part
                    self.wfile.write(part)
                    self.wfile.flush()
            except OSError:
                call['undelivered'] = True
            finally:
                parts.close()
                call['end'] = round(time.monotonic() - started, 2)

        def do_POST(self):
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if (self.headers.get('Authorization') != 'Bearer ' + key
                        or self.path != '/v1/chat/completions'):
                    return self.send_error(403)
                if not 0 < length <= MAX_REQUEST:
                    return self.send_error(413)
                request = parse_request(self.rfile.read(length), length)
                call = dict(session=self.headers.get('x-session-id'),
                            parent=self.headers.get('x-parent-session-id'), request=request,
                            start=round(time.monotonic() - started, 2))
                with lock:
                    if len(calls) >= limit:
                        return self.send_error(429)
                    calls.append(call)
            except (ValueError, OSError, RecursionError) as error:
                with lock:
                    calls.append(dict(error=type(error).__name__))
                return
            # Count the answer before sending it. The host may already be gone.
            status, mime, body = forward(request)
            if not isinstance(body, bytes):
                return self.pass_on(call, status, mime, body)
            call.update(status=status, body=body, end=round(time.monotonic() - started, 2))
            try:
                self.send_response(status)
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                call['undelivered'] = True
    return Handler


def working_in(listing, home):
    """Read lsof -Fpn output and return the processes working below home."""
    pid, found = None, set()
    for line in listing.splitlines():
        if line.startswith('p'):
            pid = int(line[1:])
        elif line.startswith('n') and Path(line[1:]).is_relative_to(home):
            found.add(pid)
    return found


def stop_leftovers(home):
    """OpenCode leaves worker processes running. Only this run uses the fresh home."""
    listing = subprocess.run(['/usr/sbin/lsof', '-w', '-a', '-u', str(os.getuid()), '-d', 'cwd', '-Fpn'],
                             capture_output=True, text=True).stdout
    found = working_in(listing, home) - {os.getpid()}
    for pid in found:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    return len(found)


def commit(project, env):
    git = ['/usr/bin/git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.org',
           '-c', 'core.hooksPath=' + os.devnull]
    for command in (['init', '-q'], ['add', '-A'], ['commit', '-qm', 'Start', '--allow-empty']):
        subprocess.run(git + command, cwd=project, env=dict(env, **GIT), check=True)


def run(arm, prompt, *, binary, rg, sources, host_deps, files=None, forward=scripted, model=None,
        permission=None, limit=8, timeout=90, customize=None, inspect=None, init_git=True):
    """Return every provider call. inspect(project) reads the result before cleanup.

    OpenCode installs its plugin library when a plugin loads. Offline that attempt
    delayed only the arms with plugins by 70 seconds, so every arm gets a copy.
    """
    key, calls, lock = secrets.token_hex(24), [], threading.Lock()
    with tempfile.TemporaryDirectory(prefix='fw-arm-') as name:
        home = Path(name).resolve()
        project, tools = home / 'project', home / 'bin'
        project.mkdir()
        tools.mkdir()
        shutil.copy2(binary, tools / 'opencode')
        shutil.copy2(rg, tools / 'rg')
        shutil.copytree(host_deps, home / 'config/opencode', symlinks=True)
        for path, content in (files or {}).items():
            (project / path).parent.mkdir(parents=True, exist_ok=True)
            (project / path).write_text(content)
        env = {'PATH': f'{tools}:/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(home), 'TMPDIR': str(home), 'TMPPREFIX': str(home / 'zsh'),
               'XDG_CONFIG_HOME': str(home / 'config'), 'XDG_DATA_HOME': str(home / 'data'),
               'XDG_CACHE_HOME': str(home / 'cache'), 'OPENCODE_DISABLE_AUTOUPDATE': 'true',
               'OPENCODE_DISABLE_MODELS_FETCH': 'true', 'NO_COLOR': '1'}
        started = time.monotonic()
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(key, forward, calls, lock, limit, started))
        server.daemon_threads = False  # server_close waits for calls in progress
        port = server.server_address[1]
        config = {'model': 'fixture/fixture', 'small_model': 'fixture/fixture',
                  'provider': {'fixture': {
                      'npm': '@ai-sdk/openai-compatible', 'name': 'Fixture',
                      'options': {'baseURL': f'http://127.0.0.1:{port}/v1', 'apiKey': key},
                      'models': {'fixture': dict(name='Fixture', **(model or {}))}}},
                  **install(arm, home, sources)}
        if permission:
            config['permission'] = permission
        if customize:
            customize(project)
        (project / 'opencode.json').write_text(json.dumps(config))
        if init_git:
            commit(project, env)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            # Ordinary commands need these two: 2>/dev/null and text blocks in zsh.
            profile = sandbox(home, port, project, env) + ' (allow file-write* (literal "/dev/null"))'
            began = time.monotonic()
            try:
                code = run_host(profile, project, env, [str(tools / 'opencode'), 'run', prompt], timeout)
            except subprocess.TimeoutExpired:
                code = 'timeout'
            seconds = round(time.monotonic() - began, 2)
        finally:
            leftovers = stop_leftovers(home)
            server.shutdown()
            server.server_close()
            thread.join()
        return dict(arm=arm, exit=code, seconds=seconds, calls=calls, leftovers=leftovers,
                    result=inspect(project) if inspect else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True, help='native OpenCode executable')
    parser.add_argument('--rg', type=Path, required=True, help='native ripgrep executable')
    parser.add_argument('--superpowers', type=Path, required=True, help='checkout of the pinned tag')
    parser.add_argument('--oh-my-opencode', type=Path, required=True, help='npm prefix of the pinned package')
    parser.add_argument('--host-deps', type=Path, required=True,
                        help='npm prefix with the matching @opencode-ai/plugin')
    args = parser.parse_args()
    sources = {'superpowers': args.superpowers, 'oh-my-opencode': args.oh_my_opencode}
    for arm in ARMS:
        row = run(arm, 'Reply with OK.', binary=args.binary, rg=args.rg, sources=sources,
                  host_deps=args.host_deps)
        first = main_request([c['request'] for c in row['calls'] if 'request' in c])
        seen = inventory(first)
        print(json.dumps(dict(arm=arm, exit=row['exit'], calls=len(row['calls']), mismatches=check(arm, seen),
                              skills=len(seen['skills']), commands=len(seen['commands']),
                              tools=len(seen['tools']),
                              first_request_bytes=len(json.dumps(first, separators=(',', ':'),
                                                                 ensure_ascii=False).encode()))), flush=True)


if __name__ == '__main__':
    main()

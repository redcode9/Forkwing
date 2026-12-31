"""Shared safeguards for opt-in macOS host activation checks."""
import json
import os
import signal
import socket
import subprocess
import sys
from pathlib import Path

MAX_REQUEST = 2_000_000


def parse_request(data, length):
    if type(length) is not int or not 0 < length <= MAX_REQUEST or len(data) != length:
        raise ValueError('invalid request length')
    try:
        result = json.loads(data)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError('invalid request') from exc
    if not isinstance(result, dict):
        raise ValueError('expected object')
    return result


def sandbox(home, port, project, env):
    if sys.platform != 'darwin' or not Path('/usr/bin/sandbox-exec').is_file():
        raise RuntimeError('macOS sandbox-exec required')
    if not str(home).isascii() or any(ch in str(home) for ch in ('"', chr(92), chr(10), chr(13))):
        raise ValueError('unsupported temporary path')
    # Deny all network except the one loopback endpoint and all home reads.
    profile = (f'(version 1) (allow default) (deny network*) '
               f'(allow network-outbound (remote tcp "localhost:{port}")) '
               f'(deny file-write*) (allow file-write* (subpath "{home}")) '
               f'(deny file-read* (subpath "/Users"))')
    with socket.socket() as denied:
        denied.bind(('127.0.0.1', 0))
        denied.listen()
        blocked_port = denied.getsockname()[1]
        check = ('import socket,sys; results=[]\n'
                 'for port in map(int, sys.argv[1:]):\n'
                 ' s=socket.socket(); s.settimeout(1)\n'
                 ' try: s.connect(("127.0.0.1",port)); results.append(True)\n'
                 ' except OSError: results.append(False)\n'
                 ' s.close()\n'
                 'sys.exit(0 if results == [True,False] else 1)')
        test = subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, '/usr/bin/python3', '-c', check, str(port), str(blocked_port)],
                              cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if test.returncode:
            raise RuntimeError('network sandbox verification failed')
    return profile


def run_host(profile, project, env, command, timeout, *, capture=False, stdin=None):
    output = subprocess.PIPE if capture else subprocess.DEVNULL
    prefix = ['/usr/bin/sandbox-exec', '-p', profile] if profile else []
    with subprocess.Popen([*prefix, *command],
                          cwd=project, env=env, start_new_session=True,
                          stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                          stdout=output, stderr=output) as process:
        try:
            if capture or stdin is not None:
                stdout, stderr = process.communicate(stdin, timeout=timeout)
                if capture:
                    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
                return process.returncode
            return process.wait(timeout=timeout)
        finally:
            # A deliberately detached child is outside this process group.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

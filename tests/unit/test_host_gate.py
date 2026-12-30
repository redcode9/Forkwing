"""Checks for the Codex probe. No model or trust decision is needed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bench.host_gate import (LOCAL_SERVER, NULL_DEVICE, REASON, ROOT, check_network, codex_checks,
                             codex_stops, model, review_terminal, sandbox)


class HostGate(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'darwin', 'macOS sandbox')
    def test_opencode_can_reach_other_local_servers_but_not_the_internet(self):
        check = """import socket
with socket.socket() as server, socket.socket() as own:
    server.bind(('127.0.0.1', 0)); server.listen()
    own.connect(server.getsockname()); server.accept()"""
        with tempfile.TemporaryDirectory() as name, model([], None) as port:
            home = Path(name).resolve()
            env = dict(HOME=str(home), PATH='/usr/bin:/bin')
            profile = sandbox(home, port, home, env) + NULL_DEVICE + LOCAL_SERVER
            check_network(profile, home, env)
            subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, '/usr/bin/python3', '-I', '-c', check],
                           cwd=home, env=env, check=True, timeout=5)

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS sandbox')
    def test_review_cannot_write_to_or_control_another_terminal(self):
        def terminal():
            master, slave = os.openpty()
            self.addCleanup(os.close, master)
            self.addCleanup(os.close, slave)
            return slave

        current, other = terminal(), terminal()
        profile = '(version 1)(allow default)(deny file-write*)' + NULL_DEVICE + review_terminal(current)
        check = """import errno, os, sys, termios
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOCTTY)
for action in (lambda: os.open(sys.argv[1], os.O_WRONLY | os.O_NOCTTY),
               lambda: termios.tcsetattr(fd, termios.TCSANOW, termios.tcgetattr(fd))):
    try:
        action()
        print('allowed')
    except (OSError, termios.error) as error:
        if error.args[0] != errno.EPERM:
            raise
        print('denied')
"""
        for fd, result in ((current, b'allowed'), (other, b'denied')):
            run = subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, '/usr/bin/python3', '-c',
                                  check, os.ttyname(fd)], capture_output=True, timeout=5)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout.splitlines(), [result, result])

    def test_only_stop_events_survive(self):
        self.assertEqual(codex_stops(b'hook: SessionStart\nno hook: Stop\n'), [])
        data = (b'\033[1mhook:\033[0m Stop\nhook: Stop Blocked\nprivate text\n'
                b'hook: Stop\nhook: Stop Completed\n')
        self.assertEqual(codex_stops(data), ['Started', 'Blocked', 'Started', 'Completed'])
        self.assertEqual(codex_stops(b'hook: Stop Failed\n'), ['Failed'])

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS sandbox')
    def test_probe_allows_the_installed_command_to_redirect_to_dev_null(self):
        with tempfile.TemporaryDirectory() as name:
            home = Path(name).resolve()
            project = home / 'test project'
            project.mkdir()
            env = dict(HOME=str(home), CODEX_HOME=str(home), PATH='/usr/bin:/bin', GIT_CONFIG_NOSYSTEM='1')
            (home / 'config.toml').touch()
            subprocess.run(['git', 'init', '-q'], cwd=project, env=env, check=True)
            subprocess.run(['node', ROOT / 'bin/forkwing.mjs', '--gate'], cwd=project, check=True, capture_output=True)
            hook = json.loads((project / '.codex/hooks.json').read_text())['hooks']['Stop'][0]['hooks'][0]['command']
            path = home / 'bin'
            path.mkdir()
            for tool in ('git', 'python3'):
                (path / tool).symlink_to('/usr/bin/' + tool)
            (home / '.profile').write_text('export PATH="$HOME/bin"\n')
            env['PATH'] = str(path)
            marker = project / '.git/forkwing' / hashlib.sha256(b'lead').hexdigest()[:16] / '01.open'
            marker.parent.mkdir(parents=True)
            with model([], None) as port:
                original = sandbox(home, port, project, env)

            def stop(profile, active=False):
                return subprocess.run(['/usr/bin/sandbox-exec', '-p', profile, '/bin/sh', '-lc', hook],
                                      cwd=project, env=env, input=json.dumps(dict(cwd=str(project), session_id='lead', stop_hook_active=active)),
                                      text=True, capture_output=True, timeout=10)

            def quiet(run):
                # Apple's launcher sometimes renews its own cache, which the sandbox denies.
                errors = [e for e in run.stderr.splitlines() if "couldn't create cache file" not in e]
                self.assertEqual((run.returncode, run.stdout, errors), (0, '', []))

            fixed = original + NULL_DEVICE
            quiet(stop(fixed))
            marker.write_text('""')
            self.assertEqual(codex_checks(home, project, original, env)['failed_check'], 'dev-null')
            denied = stop(original)
            self.assertEqual(denied.returncode, 0)
            self.assertIn('/dev/null', denied.stderr)
            self.assertTrue(marker.exists())
            self.assertEqual(codex_checks(home, project, fixed, env)['shell_exit'], 0)
            allowed = stop(fixed)
            self.assertEqual(allowed.returncode, 2)
            self.assertIn(REASON, allowed.stderr)
            self.assertFalse(marker.exists())
            marker.write_text('""')
            quiet(stop(fixed, active=True))
            for tool in ('git', 'python3'):
                (path / tool).unlink()
                quiet(stop(fixed))
                (path / tool).symlink_to('/usr/bin/' + tool)
            self.assertTrue(marker.exists())

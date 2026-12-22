"""Explicit native checks. Requires permission to start a macOS sandbox."""
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest

from isolated import child, evaluate


class IsolationProbe(unittest.TestCase):
    def test_denials(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as listener:
            root = Path(tmp) / 'checkout'
            root.mkdir()
            (root / 'visible').write_text('input')
            sentinel = root.parent / 'sentinel'
            sentinel.write_text('unchanged')
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            listener.settimeout(.1)
            source = """
import os, socket, subprocess, sys
assert open('visible').read() == 'input'
assert 'PATH' not in os.environ
for action in [lambda: open('../sentinel'), lambda: open('../sentinel', 'w'),
               lambda: open('visible', 'w'), lambda: subprocess.run([sys.executable, '-V']),
               lambda: socket.create_connection(ADDRESS)]:
    try:
        action()
    except PermissionError:
        continue
    raise AssertionError('unexpected permission')
print('ok')
"""
            self.assertEqual(child(root, source.replace('ADDRESS', repr(listener.getsockname())), {}, 5), b'ok\n')
            self.assertEqual(sentinel.read_text(), 'unchanged')
            with self.assertRaises(socket.timeout):
                listener.accept()

    def test_timeout_and_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(subprocess.TimeoutExpired):
                child(Path(tmp), 'while True: pass', {}, .3)
            with self.assertRaises(RuntimeError):
                child(Path(tmp), "print('x' * 100000)", {}, 5)

    def test_external_evaluator(self):
        base = {'a.py': 'x=0'}
        check = 'from a import x; assert x == 1'
        self.assertEqual(evaluate(base, {}, check), 'failed')
        self.assertEqual(evaluate(base, {'a.py': 'x=1'}, check), 'passed')
        self.assertEqual(evaluate(base, {'pass.txt': 'passed'}, check), 'scope')


if __name__ == '__main__':
    unittest.main()

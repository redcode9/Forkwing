"""No inference. Verify that a local-only decision runs without network access."""
from pathlib import Path
import socket

from bench.isolated import child
from tests.unit.test_eligibility import fixture


def main():
    root = Path(__file__).resolve().parents[1] / 'skills/forkwing/scripts'
    source = """
import json, socket
from core.eligibility import eligible
policy, observed, port = json.load(sys.stdin)
try:
    socket.create_connection(('127.0.0.1', port), timeout=1)
except PermissionError:
    observed['egress_verified'] = True
else:
    raise RuntimeError('network available')
assert eligible(policy, observed, now=120)
assert not eligible(policy, dict(observed, loopback_proxy=True), now=120)
assert not eligible(dict(policy, remote_fallback=True), observed, now=120)
print('local allowed, proxy and fallback refused')
"""
    with socket.socket() as sentinel:
        sentinel.bind(('127.0.0.1', 0))
        sentinel.listen()
        sentinel.settimeout(.2)
        policy, observed = fixture()
        observed.pop('egress_verified')
        report = child(root, source, [policy, observed, sentinel.getsockname()[1]], 5)
        try:
            sentinel.accept()
        except socket.timeout:
            print(report.decode().strip())
            return
        raise RuntimeError('unexpected connection')


if __name__ == '__main__':
    main()

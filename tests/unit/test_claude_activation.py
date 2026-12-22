import unittest
from unittest.mock import patch
from bench.claude_activation import markers, parse_request, probe


class MarkerTests(unittest.TestCase):
    def test_metadata_and_body_are_distinct(self):
        self.assertEqual(markers({'name': 'forkwing', 'description': 'skill'}), (True, False))
        self.assertEqual(markers({'text': '# Forkwing\nUse only for software work.'}), (False, True))
        self.assertEqual(markers({'text': 'unrelated'}), (False, False))

    def test_request_bounds(self):
        self.assertEqual(parse_request(b'{"stream":true}', 15), {'stream': True})
        for data, length in ((b'{}', -1), (b'{}', 2000001), (b'[]', 2), (b'{', 1)):
            with self.assertRaises(ValueError):
                parse_request(data, length)

    def test_unsupported_platform_refused(self):
        with patch('bench.claude_activation.sys.platform', 'linux'):
            with self.assertRaises(RuntimeError):
                probe('/does/not/matter')

    def test_timeout_stops_host_group(self):
        import signal
        import subprocess
        from bench.activation_sandbox import run_host

        with patch('bench.activation_sandbox.subprocess.Popen') as popen, \
                patch('bench.activation_sandbox.os.killpg') as kill:
            host = popen.return_value.__enter__.return_value
            host.wait.side_effect = subprocess.TimeoutExpired('fixture', 1)
            with self.assertRaises(subprocess.TimeoutExpired):
                run_host('test', '.', {}, ['fixture'], 1)
            self.assertTrue(popen.call_args.kwargs['start_new_session'])
            kill.assert_called_once_with(host.pid, signal.SIGKILL)

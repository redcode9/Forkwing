import os
from pathlib import Path
import subprocess
import sys
import unittest

HELPER = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts/forkwing.py'


class HelperUsageTests(unittest.TestCase):
    def call(self, *args):
        # A pipe that stays open behaves like a terminal where nobody types.
        read, write = os.pipe()
        try:
            return subprocess.run([sys.executable, '-B', str(HELPER), *args], stdin=read,
                                  capture_output=True, text=True, timeout=10)
        finally:
            os.close(read)
            os.close(write)

    def test_help_does_not_wait_for_input(self):
        for flag in ('--help', '-h'):
            result = self.call(flag)
            self.assertEqual(result.returncode, 0)
            for name in ('decide', 'handoff', 'review', 'repository.js_imports', 'failures'):
                self.assertIn(name, result.stdout)
            self.assertIn('JSON', result.stdout)

    def test_missing_or_unknown_command_fails_at_once(self):
        for args in ((), ('handof',), ('repository.nothing',)):
            result = self.call(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn('--help', result.stderr)


if __name__ == '__main__':
    unittest.main()

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.failures import digest
from core.handoff import encode

CLI = [sys.executable, "skills/forkwing/scripts/forkwing.py"]


class Toolkit(unittest.TestCase):
    def test_digest(self):
        raw = b"FAIL: alpha\nERROR: beta\n" + b"noise\n"*500 + b"AssertionError: mismatch\n"
        report = digest(io.BytesIO(raw), 1, 256)
        self.assertEqual(report, digest(io.BytesIO(raw), 1, 256))
        self.assertLessEqual(len(encode(report)) + 1, 256)
        self.assertEqual(report["excerpts"][:2], ["FAIL: alpha", "ERROR: beta"])
        self.assertEqual(report["excerpts"][-1], "AssertionError: mismatch")
        self.assertGreater(report["omitted_chunks"], 0)

    def test_binary_and_long(self):
        for raw in (b"", b"\xff", b"\x00"*10000, "é🌏".encode()*1000, b"\n"*500):
            report = digest(io.BytesIO(raw), 137, 256)
            self.assertLessEqual(len(encode(report))+1, 256)
            self.assertEqual(report["exit_code"], 137)
            self.assertEqual(report["input_bytes"], len(raw))

    def test_status(self):
        for code, raw in [(0, b"0 errors"), (7, b"interrupted")]:
            p = subprocess.run(CLI+["failures", "--exit-code", str(code)], input=raw, capture_output=True)
            self.assertEqual(p.returncode, code)
            self.assertEqual(json.loads(p.stdout)["exit_code"], code)

    def test_cli_handoff(self):
        raw = Path("tests/fixtures/state.json").read_bytes()
        packet = json.loads(subprocess.check_output(CLI+["handoff"], input=raw))
        self.assertEqual(packet["task"], "api")
        self.assertEqual(packet["base"], "fixture-base-01")

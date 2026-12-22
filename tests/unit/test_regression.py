import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.issue import assess


class Regression(unittest.TestCase):
    def evidence(self):
        pins = dict(base="a"*40, candidate="b"*40, suite="c"*64)
        return dict(schema_version=1, pins=pins, requirements={"tenant": ["isolation"]},
                    regressions=["isolation"], controls=["legacy", "healthy"],
                    base=dict(revision=pins["base"], suite=pins["suite"],
                              checks={"isolation":"fail", "legacy":"fail", "healthy":"pass"}),
                    candidate=dict(revision=pins["candidate"], suite=pins["suite"],
                                   checks={"isolation":"pass", "legacy":"fail", "healthy":"pass"}),
                    changed=["app.py"], implementation=["app.py"], protected=["check.py"])

    def test_external_tenant_check(self):
        fixture = json.loads(Path("bench/projects/tenant.json").read_text())
        request = self.evidence()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            check = root / "check.py"
            check.write_text(fixture["evaluator"])
            for state, source in [("base", "base"), ("candidate", "reference")]:
                (root / "app.py").write_text(fixture[source]["app.py"])
                result = subprocess.run([sys.executable, "-ISB", check, root], capture_output=True)
                if state == "base":
                    self.assertIn(b"AssertionError", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0)
                request[state]["checks"]["isolation"] = "fail" if result.returncode else "pass"
        report = assess(request)
        self.assertTrue(report["passed"])
        self.assertEqual(report["preexisting"], ["legacy"])
        self.assertEqual(report["fixed"], ["isolation"])

    def test_block_weakened_tests_and_incomplete_evidence(self):
        for changed in (["check.py"], ["app.py", "check.py"], []):
            self.assertFalse(assess(dict(self.evidence(), changed=changed))["passed"])
        for side, key, outcome in [("base","isolation","pass"), ("candidate","isolation","skip"),
                                   ("candidate","healthy","fail"), ("base","legacy","error")]:
            request = self.evidence()
            request[side]["checks"][key] = outcome
            self.assertFalse(assess(request)["passed"])
        request = self.evidence()
        del request["candidate"]["checks"]["healthy"]
        self.assertFalse(assess(request)["passed"])

    def test_swapped_or_stale_reports(self):
        for key, wrong in (("revision", "a"*40), ("suite", "d"*64)):
            request = self.evidence()
            request["candidate"][key] = wrong
            with self.assertRaises(ValueError):
                assess(request)

    def test_require_a_bug_reproduction_and_protect_subtrees(self):
        request = self.evidence()
        request["base"]["checks"]["isolation"] = "pass"
        with self.assertRaises(ValueError):
            assess(dict(request, regressions=[]))
        nested = dict(self.evidence(), protected=["tests"], changed=["app.py", "tests/check.py"])
        self.assertFalse(assess(nested)["passed"])
        with self.assertRaises(ValueError):
            assess(dict(nested, implementation=["tests/check.py"]))
        self.assertTrue(assess(dict(nested, changed=["app.py", "tests2/check.py"]))["passed"])

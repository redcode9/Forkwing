"""Public controls validate the demo scorer. No agent runs or performance claims."""
from bench.demo.review import BASE, CSV, cases, review_case
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEMO = Path(__file__).resolve().parents[2] / "bench/demo"



class Demo(unittest.TestCase):
    def score(self, task, source, failures):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "orders.py").write_text(source)
            run = subprocess.run([sys.executable, "-ISB", DEMO / "check.py", task, temp],
                                 capture_output=True, text=True, timeout=5)
        self.assertEqual(run.returncode, int(bool(failures)), run.stderr)
        self.assertIn(f"FAILED (failures={failures})" if failures else "OK", run.stderr)

    def test_typo(self):
        self.score("typo", BASE, 1)
        self.score("typo", BASE.replace("Ordres", "Orders"), 0)

    def test_export_and_missing_authorization(self):
        self.score("csv", BASE, 3)
        self.score("csv", CSV, 0)
        self.score("csv", CSV.replace("if not admin:", "if False:"), 1)

    def test_review_controls(self):
        with cases() as examples:
            self.assertEqual([(c['self_passed'], c['external_passed'], c['scoped']) for c in examples],
                             [(True, True, True), (True, True, True), (True, False, True),
                              (True, False, True), (True, True, False)])
            for case in examples:
                self.assertEqual(review_case(case)["passed"], case["name"] in ("csv", "typo"))
                self.assertIn(len(case['base']), (40, 64))
                self.assertIn(len(case['candidate']), (40, 64))
                self.assertEqual(subprocess.check_output(['git', 'status', '--porcelain'], cwd=case['root']), b'')

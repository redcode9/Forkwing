"""Public controls validate the demo scorer. No agent runs or performance claims."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEMO = Path(__file__).resolve().parents[2] / "bench/demo"
BASE = (DEMO / "base/orders.py").read_text()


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
        source = BASE.replace('    if env["PATH_INFO"] !=', '''    import csv, io
    admin = env.get("REMOTE_USER") in ADMINS
    if env["PATH_INFO"] == "/orders.csv":
        if not admin:
            start_response("403 Forbidden", [])
            return [b"Denied"]
        data = io.StringIO()
        csv.writer(data).writerows([("id", "item"), *ORDERS])
        start_response("200 OK", [("Content-Type", "text/csv"),
                                  ("Content-Disposition", "attachment")])
        return [data.getvalue().encode()]
    link = '<a href="/orders.csv">Download</a>' if admin else ''
    if env["PATH_INFO"] !=''').replace("</ul>", "</ul>{link}")
        self.score("csv", source, 0)
        self.score("csv", source.replace("if not admin:", "if False:"), 1)

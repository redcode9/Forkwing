import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.ledger import replay


def trace():
    return json.loads(Path("tests/fixtures/ledger.json").read_text())


class Ledger(unittest.TestCase):
    def test_retry_includes_timeout_once(self):
        data = trace()
        data["events"].reverse()
        result = replay(data)
        self.assertEqual(result["usage"], dict(input=15, cache=3, output=6, total=21))
        self.assertEqual(result["timeline"][3]["decision"], "retry")
        self.assertEqual(result["pending"], [1, 2])

    def test_gaps(self):
        for index in range(7):
            data = trace()
            del data["events"][index]
            self.assertIsNone(replay(data)["usage"])
        for field in ("tokens", "receipt"):
            data = trace()
            data["events"][2][field] = None
            self.assertIsNone(replay(data)["usage"])

    def test_invalid(self):
        for index, key, value in [(6,"receipt","r1"), (2,"tokens",[1,2,3]), (5,"seq",3),
                                  (3,"attempt",1), (3,"parent","b"), (4,"ms",1)]:
            data = trace()
            data["events"][index][key] = value
            with self.assertRaises(ValueError):
                replay(data)
        with self.assertRaises(ValueError):
            replay(dict(trace(), schema_version=2))

    def test_explain_only_emits_fixed_labels_and_numbers(self):
        for invalid in (False, True):
            raw = json.dumps(trace()).replace("local-a", "/private/SECRET").replace("ui", "SOURCE")
            if invalid:
                raw = raw.replace("timeout", "SECRET")
            run = subprocess.run([sys.executable, "skills/forkwing/scripts/forkwing.py", "explain"],
                                 input=raw, capture_output=True, text=True)
            self.assertEqual(run.returncode, 2 if invalid else 0)
            self.assertNotRegex(run.stdout + run.stderr, "SECRET|private|SOURCE")

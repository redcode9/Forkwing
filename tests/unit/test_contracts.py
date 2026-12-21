import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.contracts import ROOT, validate


class Contracts(unittest.TestCase):
    def test_examples(self):
        for name in ("runtime", "plan", "result"):
            validate(name, json.loads(Path(f"tests/fixtures/{name}.json").read_text()))
        with self.assertRaises(ValueError):
            validate("plan", json.loads(Path("tests/fixtures/invalid.json").read_text()))

    def test_versions(self):
        for schema in (ROOT/"schemas").glob("*.schema.json"):
            with self.assertRaises(ValueError):
                validate(schema.name.split(".")[0], {"schema_version": 2})

    def test_bad_cli(self):
        import subprocess
        for data in ("{}", "null", '{"schema_version":1,"schema_version":1}', "NaN"):
            proc = subprocess.run([sys.executable,ROOT/"scripts/forkwing.py","resolve"],
                                  input=data,text=True,capture_output=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertIn("error",json.loads(proc.stderr))

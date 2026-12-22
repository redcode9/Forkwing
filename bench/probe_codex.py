"""Opt-in native test. Uses only synthetic requests and a controlled local endpoint."""
import json
import unittest

from bench.codex_local import probe
from bench.child_lifecycle import PROFILES


class CodexLocal(unittest.TestCase):
    def test_native_child(self):
        for model in PROFILES:
            with self.subTest(model=model):
                result = probe(child=model)
                self.assertTrue(result["loaded"])
                self.assertTrue(result["child_verified"])
                self.assertTrue(result["cancelled"])
                self.assertEqual(result["held"], 0)
                self.assertIsNone(result["trace"]["usage"])
                self.assertEqual(result["trace"]["pending"], [])
                self.assertEqual(result["trace"]["timeline"][2]["kind"], "cancelled")
                print(json.dumps(result))

    def test_workspace_boundary(self):
        result = probe(writable=True)
        self.assertTrue(result["inside_written"])
        self.assertTrue(result["denied"])

    def test_cancel_orphan(self):
        result = probe(orphan=True)
        print(json.dumps(dict(case="orphan", **result)))
        self.assertTrue(result["orphan_cancelled"])
        self.assertEqual(result["held"], 0)

    def test_isolated_load_and_denial(self):
        for installed in (False, True):
            with self.subTest(installed=installed):
                result = probe(installed)
                print(json.dumps(dict(case="installed" if installed else "empty", **result)))
                self.assertEqual(result["loaded"], installed)
                self.assertTrue(result["denied"])
                self.assertEqual(result["held"], 0)
                self.assertGreater(result["used"], 0)


if __name__ == "__main__":
    unittest.main()

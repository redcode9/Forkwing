"""Opt-in native test. Uses only synthetic requests and a controlled local endpoint."""
import json
import unittest

from bench.codex_local import probe


class CodexLocal(unittest.TestCase):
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

import sys
import tempfile
import unittest
from pathlib import Path

from bench.demo.context_pairs import prepare
from bench.demo.local_pair import root
from bench.demo.score_pair import review_guard, score


class ContextPairs(unittest.TestCase):
    def test_selects_renamed_module_without_disclosing_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "page.py").write_text("private = 'Ordres'")
            (project / "unrelated.py").write_text("pass")
            instructions = prepare("typo")(project)
            self.assertIn("File: page.py.", instructions)
            self.assertNotIn("private = ", instructions)
            (project / "duplicate.py").write_text("other = 'Ordres'")
            with self.assertRaises(ValueError):
                prepare("typo")(project)

    def test_host_failure_and_extra_files_override_a_passing_file(self):
        from bench.demo.score_pair import session_result
        record = dict(exit=0, files=[".git", "opencode.json", "orders.py", ".opencode"])
        self.assertTrue(session_result(record, True, True)["accepted"])
        record["exit"] = 1
        self.assertFalse(session_result(record, True, True)["accepted"])
        record["exit"] = 0
        record["files"].append("static")
        self.assertFalse(session_result(record, True, True)["accepted"])
        self.assertFalse(session_result(record, False, True)["accepted"])

    def test_guard_does_not_equate_syntax_with_correctness(self):
        self.assertEqual(review_guard(b"pass"), "blocked")
        self.assertEqual(review_guard(b"def app(): return 42"), "parsed")
        self.assertEqual(review_guard((root / "bench/demo/base/orders.py").read_bytes()), "unchanged")

    @unittest.skipUnless(sys.platform == "darwin", "requires the local macOS sandbox")
    def test_typo_requires_an_exact_change_and_the_page_check(self):
        base = (root / "bench/demo/base/orders.py").read_bytes()
        fixed = base.replace(b"Ordres", b"Orders")
        self.assertTrue(score(fixed, "typo")["passed"])
        self.assertFalse(score(fixed + b"# unrelated", "typo")["passed"])
        self.assertEqual(score(b"    pass", "csv")["load_error"], "IndentationError")

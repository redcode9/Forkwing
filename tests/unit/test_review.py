import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.review import packet


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.file = self.root / "orders.py"
        self.file.write_text("before")
        base = self.commit()
        self.file.write_text("after")
        self.request = dict(schema_version=1, root=self.root, base=base, candidate=self.commit(),
                            scope=["orders.py"], author="builder", risks=["CSV compatibility"],
                            required=["direct-request"], rollback="Restore the old endpoint in staging")
        draft = packet(self.request)
        self.assertFalse(draft["passed"])
        self.request["review"] = dict(reviewer="independent", digest=draft["digest"],
                                      verdict="approve", checks=[
                                          dict(id="direct-request", command=["check", "csv"], exit=0)])

    def git(self, *args):
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c",
                                        "user.email=test@example.com", *args],
                                       cwd=self.root, env=env, text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD")

    def test_exact_review(self):
        report = packet(self.request)
        self.assertTrue(report["passed"])
        self.assertIn("+after", report["diff"])
        self.assertEqual(report["changed"], ["orders.py"])
        self.assertEqual(report["checks"][0]["exit"], 0)

    def test_fail_closed(self):
        for changes in (dict(reviewer="builder"), dict(digest="stale"), dict(checks=[]),
                        dict(verdict="reject"), dict(checks=[dict(id="direct-request",command=["x"],exit=1)])):
            review = dict(self.request["review"], **changes)
            self.assertFalse(packet(dict(self.request, review=review))["passed"])
        self.assertFalse(packet(dict(self.request, required=["different"]))["passed"])
        self.assertFalse(packet(dict(self.request, scope=["other"]))["passed"])

    def test_previous_approval_does_not_cover_another_in_scope_edit(self):
        self.file.write_text("changed again")
        self.request["candidate"] = self.commit()
        self.assertIn("approval for this diff required", packet(self.request)["blockers"])

    def test_unrelated_edit_blocks_even_with_new_digest(self):
        (self.root / "unrelated").write_text("outside")
        self.request["candidate"] = self.commit()
        self.request["review"]["digest"] = packet(self.request)["digest"]
        result = packet(self.request)
        self.assertFalse(result["passed"])
        self.assertEqual(result["outside"], ["unrelated"])

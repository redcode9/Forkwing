import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class CommitHook(unittest.TestCase):
    def test_branch_and_message(self):
        hook = Path(__file__).resolve().parents[2] / ".githooks/commit-msg"
        with tempfile.TemporaryDirectory() as directory:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            subprocess.run(["git", "init", "-q"], cwd=directory, env=env, check=True)
            message = Path(directory) / "message"

            def accepts(branch, subject="Keep local edits"):
                subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/" + branch],
                               cwd=directory, env=env, check=True)
                message.write_text(subject + "\n")
                return subprocess.run([hook, message], cwd=directory, env=env,
                                      capture_output=True).returncode == 0

            for branch in ("main", "develop", "feature/save", "hotfix/save", "release/1.3.0"):
                self.assertTrue(accepts(branch), branch)
            self.assertFalse(accepts("other"))
            self.assertFalse(accepts("feature/bot"))
            self.assertFalse(accepts("develop", "A" * 61))
            self.assertFalse(accepts("develop", "Save\n\nCo-authored-by: unexpected"))

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.repository import window


class Window(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "large.txt"
        self.path.write_bytes(b"a"*65535 + "🌿\r\n".encode() + b"z"*75000)
        self.git("init", "-q")
        self.git("add", "large.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base")
        self.args = dict(root=self.root, path="large.txt", consumer="review")

    def git(self, *args):
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", *args], cwd=self.root, check=True, env=env)

    def test_exact_reconstruction(self):
        request = dict(self.args)
        data = bytearray()
        while True:
            result = window(request)
            chunk = result["content"].encode()
            self.assertLessEqual(len(chunk), 65536)
            data.extend(chunk)
            if result["next"] is None:
                break
            request.update(offset=result["next"], snapshot=result["snapshot"])
        self.assertEqual(bytes(data), self.path.read_bytes())

    def test_scope_and_mutation(self):
        first = window(self.args)
        prior = dict(self.args, prior=first["key"])
        self.assertTrue(window(prior)["unchanged"])
        self.assertFalse(window(dict(prior, consumer="other"))["unchanged"])
        self.git("switch", "-qc", "alternate")
        self.assertFalse(window(prior)["unchanged"])
        previous = window(self.args)
        self.path.write_bytes(b"x" + self.path.read_bytes()[1:])
        self.assertFalse(window(dict(self.args, prior=previous["key"]))["unchanged"])
        with self.assertRaises(ValueError):
            window(dict(self.args, offset=65535, snapshot=previous["snapshot"]))
        self.path.rename(self.root / "renamed.txt")
        with self.assertRaises(FileNotFoundError):
            window(prior)
        renamed = dict(prior, path="renamed.txt")
        self.assertFalse(window(renamed)["unchanged"])
        (self.root / "renamed.txt").unlink()
        with self.assertRaises(FileNotFoundError):
            window(renamed)

    def test_invalid_ranges_and_encoding(self):
        for changes in (dict(offset=65536), dict(offset=-1), dict(limit=3), dict(consumer="")):
            with self.assertRaises(ValueError):
                window(dict(self.args, **changes))
        for bad in (b"\x00", b"\xe2\x82"):
            self.path.write_bytes(bad)
            with self.assertRaises(ValueError):
                window(self.args)

    def test_continuation_requires_original_snapshot(self):
        first = window(dict(self.args, limit=16))
        self.path.write_bytes(b"x" + self.path.read_bytes()[1:])
        with self.assertRaises(ValueError):
            window(dict(self.args, offset=first["next"]))

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, "skills/forkwing/scripts")
from core.repository import COMMANDS, MAX_BYTES, locate


class Locate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "a").write_text("Ordres\nother Ordres\n")
        (self.root / "b").write_text("other")
        self.request = dict(root=self.root, paths=["a", "b"], literal="Ordres")

    def test_locations_do_not_include_source(self):
        report = locate(self.request)
        self.assertEqual(report, {"matches": [{"path": "a", "lines": [1, 2]}], "unique_path": "a"})
        (self.root / "b").write_text("Ordres")
        self.assertIsNone(locate(self.request)["unique_path"])
        self.assertIsNone(locate(dict(self.request, literal="absent"))["unique_path"])

    def test_no_partial_matches_for_unsafe_or_incomplete_scopes(self):
        (self.root / ".hidden").write_text("x")
        for paths in ([], ["a", ".hidden"], ["../outside"], ["a", "missing"]):
            with self.assertRaises((ValueError, OSError)):
                locate(dict(self.request, paths=paths))
        for content in (b"\x00", b"\xff", b"x" * (MAX_BYTES + 1)):
            (self.root / "b").write_bytes(content)
            with self.assertRaises(ValueError):
                locate(self.request)

    def test_focus_stops_repeated_reads_and_handles_ambiguity(self):
        focus = COMMANDS["repository.focus"]
        first = focus(self.request)
        self.assertEqual(first["action"], "read")
        self.assertNotIn("Ordres", first["instructions"])
        self.assertEqual(focus(dict(self.request, previous=first["key"]))["action"], "stop")
        (self.root / "a").write_text("changed Ordres")
        self.assertEqual(focus(dict(self.request, previous=first["key"]))["action"], "read")
        (self.root / "b").write_text("Ordres")
        self.assertEqual(focus(self.request)["action"], "clarify")
        self.assertEqual(focus(dict(self.request, literal="unknown"))["action"], "clarify")

    def test_cli(self):
        path = Path("skills/forkwing/scripts/forkwing.py").resolve()
        result = subprocess.run([sys.executable, path, "repository.focus"], cwd=self.root,
                                input=json.dumps(dict(paths=["a"], literal="Ordres")),
                                text=True, capture_output=True, check=True)
        hint = json.loads(result.stdout)
        self.assertEqual((hint["action"], hint["path"]), ("read", "a"))
        self.assertIn("File: a.", hint["instructions"])
        self.assertNotIn("Ordres", hint["instructions"])

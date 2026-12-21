import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.handoff import handoff, encode


class Handoff(unittest.TestCase):
    def setUp(self):
        self.state = json.loads(Path("tests/fixtures/state.json").read_text())
        self.job = self.state["assignment"]

    def test_scope_and_constraints(self):
        self.state["secret"] = "SECRET"
        self.state["plan"]["constraints"] = ["global"]
        self.state["plan"]["nodes"][1]["constraints"] = ["global", "local"]
        self.state["budget"] = {"tokens": {"remaining": 500, "total": 600, "private": "SECRET"}}
        result = handoff(self.state)
        self.assertNotIn(b"SECRET", encode(result))
        self.assertNotIn(b"ui/export", encode(result))
        self.assertEqual(result["constraints"], ["global", "local", *self.job["constraints"]])
        self.assertFalse(result["delegate"])
        self.assertEqual(result["checks"], ["allowed", "forbidden"])
        self.assertEqual(result["shared_budget"]["tokens"]["remaining"], 500)

    def test_fail_closed(self):
        for change in (dict(attempt=3), dict(base=""), dict(task="verify"),
                       dict(schema_version=2), dict(constraints="wrong")):
            with self.assertRaises(ValueError):
                handoff(dict(self.state, assignment={**self.job, **change}))
        self.state["runtime"]["local_only"] = True
        with self.assertRaises(ValueError):
            handoff(self.state)

    def test_bytes(self):
        self.job["goal"] = "日本語"
        self.job["max_bytes"] = len(encode(handoff(self.state))) + 1
        handoff(self.state)
        self.job["max_bytes"] -= 1
        with self.assertRaises(ValueError):
            handoff(self.state)

    def test_guidance(self):
        self.assertIn("steps", handoff(self.state))
        self.job["task"] = "ui"
        self.assertNotIn("steps", handoff(self.state))
        self.job["attempt"] = 2
        self.assertIn("steps", handoff(self.state))
        self.job["guidance"] = "concise"
        self.assertNotIn("steps", handoff(self.state))

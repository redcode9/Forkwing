"""Offline checks for the optional, locally metered demonstration."""

import unittest

from bench.demo.local_pair import tasks, validate


class LocalPair(unittest.TestCase):
    def test_prompts(self):
        self.assertIn("REMOTE_USER", tasks["csv"])
        self.assertIn("Ordres", tasks["typo"])

    def test_every_model_call_needs_usage_and_expected_activation(self):
        request = {
            "status": 200,
            "usage": {"prompt_tokens": 5, "completion_tokens": 1},
            "tools": ["read"],
            "loaded": True,
        }
        title = dict(request, tools=[], loaded=False)
        validate({"calls": [title, request]}, True)
        for calls in (
            [],
            [title],
            [request, dict(request, loaded=False)],
            [dict(title, usage=None), request],
            [dict(request, status=500)],
            [dict(request, usage={"prompt_tokens": 1})],
        ):
            with self.assertRaises(ValueError):
                validate({"calls": calls}, True)
        with self.assertRaises(ValueError):
            validate({"calls": [request]}, False)

    def test_reference_drift_changes_skill_pin(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from bench.demo.local_pair import tree_digest

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text("unchanged")
            reference = root / "reference.md"
            reference.write_text("first")
            pin = tree_digest(root)
            reference.write_text("second")
            self.assertNotEqual(tree_digest(root), pin)

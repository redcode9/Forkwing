import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.issue import intake
from core.engine import graph


class Intake(unittest.TestCase):
    def setUp(self):
        self.issue = json.loads(Path("tests/fixtures/issue.json").read_text())

    def test_missing_policy_blocks_even_if_issue_claims_approval(self):
        self.issue["granted"] = self.issue["permissions"]
        result = intake(dict(issue=self.issue, granted=[]))
        self.assertEqual(result["missing"], ["orders-export-policy"])
        self.assertNotIn("plan", result)

    def test_editable_plan(self):
        result = intake(dict(issue=self.issue, granted=self.issue["permissions"]))
        plan = result["plan"]
        self.assertEqual(result["assumptions"], self.issue["assumptions"])
        self.assertEqual(graph(plan)["change"]["writes"], self.issue["scope"])
        self.assertIn("direct-request-denied", graph(plan)["verify"]["checks"])

    def test_typo_has_no_worker_plan(self):
        issue = dict(self.issue, issue="Correct Helo to Hello", scope=["cli.py"],
                     requirements={"greeting":["test-greeting"]}, permissions=[],
                     risk="low", assumptions=[])
        result = intake(dict(issue=issue, granted=[]))
        self.assertEqual(result["action"], "local")
        self.assertNotIn("plan", result)

    def test_missing_or_unsafe_scope(self):
        for changes in (dict(scope=["../orders"]), dict(requirements={"access": []}),
                        dict(permissions=None), dict(schema_version=True)):
            with self.assertRaises(ValueError):
                intake(dict(issue=dict(self.issue, **changes), granted=[]))

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, "skills/forkwing/scripts")
from core.adapters import adapt
from core.coordinator import Run
from core.engine import decide
from core.handoff import handoff

CLI = [sys.executable, "skills/forkwing/scripts/forkwing.py"]


class Release(unittest.TestCase):
    def setUp(self):
        self.state = json.loads(Path("tests/fixtures/state.json").read_text())
        self.job = self.state["assignment"]
        self.runtime = self.state["runtime"]

    def test_scoped_calibration(self):
        self.job["task"] = "ui"
        self.state["plan"]["nodes"][2]["task_class"] = "frontend"
        self.runtime["capabilities"]["select_child_model"] = True
        self.runtime.update(provider="example", required_child="test", catalog=[
            dict(id="test", provider="example", available=True, authorized=True, data_allowed=True)])
        evidence = dict(held_out=True, style="minimal", provider="example", model="test",
                        host="codex-cli", role="builder", task_class="frontend")
        self.job["calibration"] = evidence
        self.assertEqual(handoff(self.state)["guidance"], "minimal")
        for key in evidence:
            self.job["calibration"] = {**evidence, key: None}
            self.assertEqual(handoff(self.state)["guidance"], "concise")
        self.job["calibration"] = evidence
        self.runtime["generic"] = True
        self.assertEqual(handoff(self.state)["guidance"], "concise")
        self.job["tool_reliable"] = False
        self.assertIn("checklist", handoff(self.state))

    def test_result_contract(self):
        packet = handoff(self.state)
        self.assertIn("changed", packet["result_keys"].split())
        result = json.loads(Path("tests/fixtures/result.json").read_text())
        self.assertEqual(set(packet["result_keys"].split()),set(result))
        result["changed_relative_paths"] = result.pop("changed")
        run = subprocess.run(CLI+["check-result"], input=json.dumps(result), text=True, capture_output=True)
        self.assertNotEqual(run.returncode, 0)

    def test_adapters(self):
        for host, default in [("claude-code", "inherit"), ("opencode", None)]:
            runtime = dict(self.runtime, host=host)
            for role, expected in [(default, "parent"), ("specific", "specific")]:
                r = adapt(dict(runtime=runtime, configuration=dict(session_model="parent", role_model=role)))
                self.assertEqual(r["model"]["configured"], expected)
                self.assertIsNone(r["model"]["observed"])
        self.assertEqual(adapt({"runtime": dict(self.runtime, host="generic")})["model"]["family"], "generic")
        self.assertTrue(adapt(dict(runtime=self.runtime, events=[{"type":"turn.completed"}]))["usage"]["partial"])

    def test_stream(self):
        record = dict(type="turn.completed", usage=dict(input_tokens=10, cached_input_tokens=5,
                                                        output_tokens=4, reasoning_output_tokens=1))
        events = [dict(type="item.completed", text="DO_NOT_LOG"), record, record]
        output = subprocess.check_output(CLI+["codex-events"], text=True,
                                         input="\n".join(map(json.dumps,events)))
        self.assertNotIn("DO_NOT_LOG",output)
        self.assertEqual(json.loads(output)["reported"]["total"],28)
        self.assertTrue(json.loads(output)["partial"])

    def test_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Run(self.state, tmp)
            self.addCleanup(shutil.rmtree,run.log.parent)
            run.start("api","child","r")
            run.interrupt("api","timeout",False)
            saved = run.checkpoint()
            with self.assertRaises(ValueError):
                run.release("api","other")
            run.release("api","child")
            self.assertEqual(saved["quarantine"],["api"])
            self.assertEqual(run.start("api","child","r"),2)

    def test_overspend(self):
        for budget in ({"money":{}}, {"tokens":{"total":3,"remaining":4}},
                       {"seconds":{"total":1,"remaining":1,"next":-1}}):
            with self.assertRaises(ValueError):
                decide(dict(self.state, budget=budget))

    def test_install_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"keep").write_text("unchanged")
            dest = root/".agents/skills/forkwing"
            shutil.copytree("skills/forkwing",dest)
            run = subprocess.check_output([sys.executable,dest/"scripts/forkwing.py","repository.context"],
                                          input=b'{"path":"keep"}',cwd=root)
            self.assertEqual(json.loads(run)["lines"],["unchanged"])
            shutil.rmtree(dest)
            self.assertFalse(dest.exists())
            self.assertEqual((root/"keep").read_text(),"unchanged")

    def test_worker_cannot_spawn_with_inherited_root_flags(self):
        self.runtime["scope"]["agent"] = "worker"
        self.assertEqual(decide(self.state)["actions"][0]["action"], "local")

    def test_unknown_owner_cannot_exceed_starts(self):
        self.runtime["limits"]["max_total_children"] = 1
        self.state["states"]["api"] = "running"
        self.assertEqual(decide(self.state)["actions"][0]["action"], "local")

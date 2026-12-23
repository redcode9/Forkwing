import json
import sys
import tempfile
import unittest
import shutil
from pathlib import Path
sys.path.insert(0,"skills/forkwing/scripts")
from core.engine import decide, graph
from core.coordinator import Run, usage
from core.adapters import codex


def load(name):
    return json.loads(Path("tests/fixtures",name+".json").read_text())


class Cases(unittest.TestCase):
    def setUp(self):
        self.s = load("state")
        self.r = self.s["runtime"]
        self.nodes = self.s["plan"]["nodes"]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.run = Run(self.s,self.root)
        self.addCleanup(shutil.rmtree,self.run.log.parent)

    def actions(self):
        return [(a["action"],a["task"]) for a in decide(self.s)["actions"]]

    def test_T06(self):
        self.assertEqual(self.actions(),[("spawn","api"),("spawn","ui")])
        self.r["copies_verified"] = False
        self.assertEqual(self.actions(),[("local","api")])
        self.r["copies_verified"] = True
        self.r["capabilities"]["isolated_writes"] = False
        self.assertEqual(self.actions(),[("local","api")])
        self.s["states"].update(api="verified",ui="verified")
        self.assertEqual(self.actions(),[("spawn","verify")])

    def test_T07(self):
        (self.root/"link").symlink_to(self.root.parent)
        for path in ["../bad","link/out","/tmp/x","C:/file"]:
            self.nodes[1]["reads"] = [path]
            with self.assertRaises(ValueError):
                graph(self.s["plan"],self.root)
        self.nodes[1]["reads"] = []
        for dep in ["api","missing"]:
            self.nodes[1]["needs"] = [dep]
            with self.assertRaises(ValueError):
                graph(self.s["plan"],self.root)

    def test_T08(self):
        for key in ["resources","writes"]:
            for n in self.nodes[1:3]:
                n[key] = ["lock"]
            self.assertEqual(len(self.actions()),1)
            for n in self.nodes[1:3]:
                n[key] = []

    def submit(self,attempt=1):
        result = dict(load("result"),summary="SECRET",attempt=attempt)
        return self.run.submit(result,"worker",{p:"ok" for p in result["changed"]})

    def test_T09(self):
        self.run.start("api","worker","fixture-base-01")
        self.run.interrupt("api","timeout")
        self.run.start("api","worker","fixture-base-01")
        self.assertFalse(self.submit())
        self.assertTrue(self.submit(2))
        self.assertFalse(self.submit(2))
        self.assertTrue(self.run.integrate("api"))
        with self.assertRaises(ValueError):
            self.run.integrate("api")

    def test_T10(self):
        self.s["budget"] = {"tokens":{"total":100,"remaining":15}}
        self.assertEqual(self.actions(),[("stop",None)])

    def test_T11(self):
        self.run.start("api","worker","fixture-base-01")
        self.submit()
        self.run.integrate("api")
        self.run.verify("api",{"allowed":True,"forbidden":False})
        self.assertEqual(self.s["states"]["api"],"failed")
        self.assertEqual(self.actions(),[("local","ui")])
        self.s["states"]["ui"]="verified"
        self.assertEqual(self.actions(),[("stop",None)])

    def test_T12(self):
        self.run.start("api","worker","fixture-base-01")
        self.submit()
        self.assertNotIn("SECRET",self.run.log.read_text())
        record = {"type":"turn.completed","usage":dict(input_tokens=7,cached_input_tokens=2,output_tokens=3)}
        data = codex(self.r,[record],["child"])["usage"]
        self.assertTrue(data["partial"])
        self.assertEqual(data["total"],10)
        self.assertEqual(usage([("a",1,"delta",[1,0,2])]*2,["a"])["total"],3)

    def test_T16(self):
        self.run.start("api","worker","fixture-base-01")
        self.submit()
        path = self.root/"api/export.py"
        path.parent.mkdir()
        path.write_text("user")
        self.assertFalse(self.run.integrate("api"))
        self.assertEqual(path.read_text(),"user")
        self.assertEqual(self.s["states"]["api"],"blocked")

    def test_resume_and_final(self):
        self.run.start("api","worker","fixture-base-01")
        self.run.start("ui","second","fixture-base-01")
        self.submit()
        ui = dict(load("result"),task="ui",changed=self.nodes[2]["writes"])
        self.run.submit(ui,"second",{p:"ok" for p in ui["changed"]})
        saved = json.loads(json.dumps(self.run.checkpoint()))
        restored = Run.restore(load("state"),self.root,saved,{"api":"worker","ui":"second"},self.run.results)
        self.addCleanup(shutil.rmtree,restored.log.parent)
        for k,n in zip(("api","ui"),self.nodes[1:3]):
            self.assertTrue(restored.integrate(k))
            restored.verify(k,dict.fromkeys(n["checks"],True))
        restored.start("verify","third","integrated")
        result = dict(load("result"),task="verify",changed=[],base="integrated")
        restored.submit(result,"third",{})
        restored.verify("verify",dict.fromkeys(self.nodes[-1]["checks"],True))
        self.assertEqual(restored.finish({"regression":False})["actions"][0]["reason"],"failed")

    def test_budget_and_history(self):
        self.s["history"] = dict(serial=10,parallel=6,startup=2,exchange=1,integration=1)
        self.assertEqual(self.actions(),[("local","api")])
        self.s["history"]=None
        self.r["resources"]={"max_active_children":0}
        self.assertEqual(self.actions(),[("local","api")])
        self.s["budget"]={"cost":dict(total=10,remaining=10,hard=True)}
        self.assertEqual(self.actions(),[("stop",None)])

    def test_late_timeout(self):
        self.run.start("api","worker","fixture-base-01")
        self.run.interrupt("api","timeout",False)
        self.r["copies_verified"]=False
        self.assertEqual(self.actions(),[("wait",None)])
        self.assertFalse(self.submit())

    def test_second_timeout(self):
        for _ in range(2):
            self.run.start("api","worker","fixture-base-01")
            self.run.interrupt("api","timeout")
        self.assertEqual(self.run.status["api"],"cancelled")

    def test_portable_parity(self):
        path = Path("skills/forkwing/references/review-helpers.md")
        rows = [line.strip("|").split("|") for line in path.read_text().splitlines() if line.startswith("| ")]
        for case,expected in rows[1:]:
            self.s = load("state")
            r = self.s["runtime"]
            match case.strip():
                case "shared workspace": r["copies_verified"]=False
                case "permission unknown": del r["permission"]
                case "local only": r["local_only"]=True
                case "exhausted": self.s["budget"]={"tokens":{"remaining":0,"total":100}}
                case "review ready": self.s["states"].update(api="verified",ui="verified")
                case "isolated": pass
                case _: self.fail(case)
            actual = ", ".join(" ".join(filter(None,a)) for a in self.actions())
            self.assertEqual(actual,expected.strip())


class Accounting(unittest.TestCase):
    def test_consumption_cannot_disappear(self):
        first = ('a', 2, 'delta', [7, 2, 3])
        for bad in [('a', 2, 'delta', [7, 2, 4]), ('a', 3, 'cumulative', [6, 2, 3]),
                    ('a', 1, 'delta', [1, 0, 0]), ('a', 3, 'delta', [1, 2, 0])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                usage([first, bad], ['a'])
        rows = [first, ('b', 1, 'delta', [1, 0, 2]), ('a', 3, 'cumulative', [9, 3, 5]), first]
        self.assertEqual(usage(rows, ['a', 'b'])['total'], 17)

    def test_failed_attempt_marks_usage_partial(self):
        events = [{'type': 'turn.failed'}, {'type': 'turn.completed', 'usage':
                  dict(input_tokens=7, cached_input_tokens=2, output_tokens=3)}]
        self.assertTrue(codex(load('state')['runtime'], events)['usage']['partial'])

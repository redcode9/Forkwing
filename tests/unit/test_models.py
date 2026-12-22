import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.models import resolve, family, route, ROOT


class Models(unittest.TestCase):
    def setUp(self):
        self.r = json.loads(Path("tests/fixtures/runtime.json").read_text())

    def test_T01(self):
        self.r["catalog"] = ["a","b"]
        self.assertIsNone(resolve(self.r)["model"]["observed"])

    def test_T02(self):
        for pairs in [[["a:x","a:y"],["a:y","a:x"]], [["a:x","a:y"]]*2]:
            with self.assertRaises(ValueError):
                family("a","x",{"aliases":pairs})
        self.r["provider"] = "openai"
        self.r["model"]["observed"] = "gpt-4.1"
        parent = resolve(self.r)
        self.r["scope"] = dict(self.r["scope"],agent="child")
        self.r["model"]["observed"] = "unknown"
        self.assertEqual(resolve(self.r)["model"]["family"], "generic")
        self.assertEqual(parent["model"]["family"], "gpt")
        self.r["model"]["evidence"] = [{"source":"host.agent","id":"other"}]
        self.assertTrue(resolve(self.r)["model"]["conflict"])
        for key,p in json.loads((ROOT/"profiles/families.json").read_text()).items():
            self.assertEqual(family(*key.partition(":")[::2]),p["family"])

    def test_install(self):
        body = (ROOT/"SKILL.md").read_bytes()
        self.assertLessEqual(len(body),6144)
        self.assertLessEqual(len(body.splitlines()),150)
        self.assertTrue(body.startswith(b"---\nname: forkwing\ndescription:"))
        with tempfile.TemporaryDirectory() as tmp:
            skill = shutil.copytree(ROOT,Path(tmp)/".agents/skills/forkwing")
            run = subprocess.run([sys.executable,skill/"scripts/forkwing.py","resolve"],
                cwd=tmp,input=json.dumps(self.r),text=True,capture_output=True,check=True)
            self.assertEqual(json.loads(run.stdout)["model"]["family"],"generic")

    def test_T03_T04(self):
        from core.policy import strategy
        r = dict(self.r, permission=True, instructions_allow=True)
        self.assertEqual(strategy(r,2,"explorer"),("spawn",None))
        self.assertEqual(strategy(dict(r,local_only=True),2,"builder")[0],"local")
        r["capabilities"]["spawn"] = False
        self.assertEqual(strategy(r,2,"builder")[0],"local")

    def test_T05(self):
        from core.policy import strategy
        self.assertEqual(strategy(dict(self.r,permission=True,instructions_allow=True),1,"builder")[0],"local")
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git","init","-q",tmp],check=True)
            shutil.copytree(ROOT,Path(tmp)/".agents/skills/forkwing")
            cli = Path(tmp)/"cli.py"
            cli.write_text("print('Helo')")
            def output():
                return subprocess.check_output([sys.executable,cli],text=True).strip()
            self.assertEqual(output(),"Helo")
            cli.write_text(cli.read_text().replace("Helo","Hello"))
            self.assertEqual(output(),"Hello")

    def test_routing(self):
        self.r["provider"]="openai"
        self.r["capabilities"]["select_child_model"]=True
        self.r["quality_floor"]=.9
        candidate=dict(id="a",provider="openai",role="builder",available=True,
                       authorized=True,data_allowed=True,quality=.91,cost=2,comparable=True)
        self.r["catalog"]=[candidate,dict(candidate,id="b",cost=1),
                           dict(candidate,id="c",provider="other",cost=0)]
        self.assertEqual(route(self.r,"builder"),"b")
        self.assertIsNone(route(self.r,"explorer"))
        with self.assertRaises(ValueError):
            route(dict(self.r,required_child="absent"),"builder")

    def test_conservative_routing(self):
        r = dict(self.r, provider='example', quality_floor=.9, conservative_routing=True)
        r['capabilities']['select_child_model'] = True
        cheap = dict(provider='example', role='builder', available=True, authorized=True,
                     data_allowed=True, comparable=True, held_out=True, quality=1, cost=1,
                     id='cheap', independent_tasks=10, accepted=10)
        strong = dict(cheap, id='strong', cost=2, independent_tasks=500, accepted=490)
        r['catalog'] = [cheap, strong]
        self.assertEqual(route(r, 'builder'), 'strong')
        self.assertEqual(route(dict(r, conservative_routing=False), 'builder'), 'cheap')
        for change in (dict(authorized=False), dict(held_out=False), dict(accepted=501),
                       dict(cost=-1), dict(cost=None), dict(accepted=True)):
            self.assertIsNone(route(dict(r, catalog=[cheap, dict(strong, **change)]), 'builder'))

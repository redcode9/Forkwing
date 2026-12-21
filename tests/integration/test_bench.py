import unittest
from bench.report import metrics,paired
from bench.runner import preflight, evaluate, fixture


class Bench(unittest.TestCase):
    def test_T13(self):
        rows = [dict(success=i==1,tokens=100*i,seconds=i,usage_complete=True) for i in (1,2)]
        self.assertEqual(metrics(rows)["tokens_per_success"],300)
        self.assertEqual(metrics(rows)["success"],.5)
        rows[1]["usage_complete"]=False
        self.assertIsNone(metrics(rows)["tokens_per_success"])
        self.assertIsNone(metrics(rows[1:])["tokens_per_success"])

    def test_T14(self):
        rows = [dict(category="x",task=i,arm=a,rep=j,seconds=1,usage_complete=True,
                     success=i+j>0 or a=="C",tokens=100+i) for i in range(3)
                for a in "BC" for j in range(2)]
        first = paired(rows,42)
        self.assertEqual(first,paired(rows,42))
        self.assertAlmostEqual(first["success_difference"]["point"],1/6)

    def test_T15(self):
        for skills,base in [(["forkwing"],"bad"),(["forkwing","superpowers"],"ok")]:
            with self.assertRaises(ValueError):
                preflight("C",skills,base,"ok")

    def test_network(self):
        with self.assertRaises(RuntimeError):
            evaluate({},{},"import socket; socket.socket()")

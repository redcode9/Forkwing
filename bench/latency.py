"""Measure the bundled examples in process and through the actual CLI."""
import json
import platform
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/"skills/forkwing/scripts"
sys.path.insert(0,str(SCRIPTS))
from core.engine import decide
from core.models import resolve


def measure(fn,n):
    fn()
    samples = []
    for _ in range(n):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns()-start)/1e6)
    return dict(n=n,median_ms=median(samples),p95_ms=sorted(samples)[int(.95*n)-1],
                samples_ms=samples)


if __name__=="__main__":
    report = dict(schema_version=1,python=platform.python_version(),machine=platform.machine(),
                  system=platform.system(),measurements={})
    for fn,name in [(resolve,"runtime"),(decide,"state")]:
        raw = (ROOT/f"tests/fixtures/{name}.json").read_bytes()
        data = json.loads(raw)
        def cli():
            return subprocess.check_output([sys.executable,SCRIPTS/"forkwing.py",fn.__name__],
                                           input=raw,cwd=ROOT)
        if json.loads(cli())!=fn(data):
            raise ValueError("CLI output mismatch")
        for mode,call,n in [("process",cli,20),("function",lambda:fn(data),200)]:
            key = fn.__name__+"_"+mode
            record = measure(call,n)
            report["measurements"][key] = record
            print(key, "median %.3f ms, p95 %.3f ms"%(record["median_ms"],record["p95_ms"]))
    out = ROOT/"out"
    out.mkdir(exist_ok=True)
    (out/"latency.json").write_text(json.dumps(report,indent=2))

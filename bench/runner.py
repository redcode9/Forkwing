"""Offline harness for bundled, trusted synthetic fixtures only."""
import argparse
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = {"A":[], "B":["superpowers"], "C":["forkwing"]}


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def preflight(arm,loaded,revision,expected):
    if loaded != ARMS[arm] or not expected or revision != expected:
        raise ValueError("baseline or skill mismatch")


def matrix(m):
    if (m["schema_version"]!=1 or m["arms"]!=list(ARMS) or m["repetitions"]<1 or
        m["limits"]["seconds"]<=0 or len(set(m["tasks"]))!=len(m["tasks"]) or not m["tasks"]):
        raise ValueError("invalid experiment")
    rng = random.Random(m["seed"])
    for task in m["tasks"]:
        if not task.isidentifier():
            raise ValueError("unsafe task")
        for rep in range(m["repetitions"]):
            for arm in rng.sample(m["arms"],3):
                yield task,rep,arm


def offline(event,args):
    if event.startswith("socket."):
        raise RuntimeError("offline network violation")


def write(root,files):
    for name,value in files.items():
        path = root/name
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("outside checkout")
        path.parent.mkdir(parents=True,exist_ok=True)
        if isinstance(value, bytes):
            path.write_bytes(value)
        else:
            path.write_text(value)


GUARD = """
import sys
def offline(event,args):
    if event.startswith(('socket.', 'subprocess.', 'os.system')):
        print('OFFLINE VIOLATION', file=sys.stderr)
        raise SystemExit(90)
sys.addaudithook(offline)
sys.path.insert(0,'.')
"""


def evaluate(base,patch,check):
    if not patch.keys() <= base.keys():
        return "scope"
    with tempfile.TemporaryDirectory() as tmp:
        write(Path(tmp),base)
        write(Path(tmp),patch)
        proc = subprocess.run([sys.executable,"-ISB","-c",GUARD+check],cwd=tmp,
                              capture_output=True,timeout=10)
        if b"OFFLINE VIOLATION" in proc.stderr or (proc.returncode and b"AssertionError" not in proc.stderr):
            raise RuntimeError("fixture infrastructure failure: "+proc.stderr.decode()[-150:])
        return "failed" if proc.returncode else "passed"


def fixture(task):
    return [json.loads((HERE/d/(task+".json")).read_text()) for d in ("fixtures","evaluators")]


def revisions(root, task):
    """Create reproducible fixture commits without inheriting user Git settings."""
    env = dict(PATH=os.environ["PATH"], HOME=str(root.parent),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE="2001-01-01T00:00:00Z", GIT_COMMITTER_DATE="2001-01-01T00:00:00Z",
               GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
               GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid")
    result = {}
    for directory in (["client","service"] if task=="multi" else ["."]):
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=root/directory,env=env,text=True).strip()
        git("init","-q","--template=")
        git("add",".")
        git("commit","-qm","Fixture base")
        result[directory] = git("rev-parse","HEAD")
    return result


def smoke(m,rows):
    if m["name"]!="smoke" or m["synthetic"] is not True:
        raise ValueError("only synthetic smoke can run offline")
    suite = {task:fixture(task) for task in m["tasks"]}
    pins = {}
    for task,(f,e) in suite.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"repo"
            write(root,f["base"])
            pins[task] = revisions(root,task)
        if (evaluate(f["base"],{},e["check"])!="failed" or
            evaluate(f["base"],e["reference"],e["check"])!="passed"):
            raise ValueError("fixture calibration failed: "+task)
    frozen = dict(m,pins=pins,order=rows,suite_hash=digest(suite),python=platform.python_version(),
                  runner=digest(Path(__file__).read_text()))
    raw = []
    for task,rep,arm in rows:
        f,e = suite[task]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"repo"
            config = Path(tmp)/"config"
            config.mkdir()
            write(root,f["base"])
            preflight(arm,ARMS[arm],revisions(root,task),pins[task])
            (config/"skills.json").write_text(json.dumps(ARMS[arm]))
            actual = {k:(root/k).read_text() for k in f["base"]}
            preflight(arm,json.loads((config/"skills.json").read_text()),digest(actual),digest(f["base"]))
            start = time.perf_counter()
            # Scripted replay for harness testing. No agent sees the evaluator.
            write(root,dict(e["reference"]))
            patch = {k:(root/k).read_text() for k in actual if (root/k).read_text()!=actual[k]}
            elapsed = time.perf_counter()-start
            start = time.perf_counter()
            outcome = evaluate(actual,patch,e["check"])
            limit = m["limits"]["seconds"]
            if elapsed>limit:
                outcome = "timeout"
            raw.append(dict(schema_version=1,task=task,category=task,rep=rep,arm=arm,
                synthetic=True,success=outcome=="passed",outcome=outcome,seconds=min(limit,elapsed),
                evaluator_seconds=time.perf_counter()-start,diff=digest(patch),tokens=None,
                cost=None,critical=outcome=="scope",manifest=digest(frozen),usage_complete=False,
                events=["preflight","scripted replay",outcome],load=os.getloadavg()[0] if hasattr(os,"getloadavg") else None))
    out = Path("out/smoke")
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(frozen,indent=2))
    (out/"runs.jsonl").write_text("".join(json.dumps(r)+"\n" for r in raw))
    print("Synthetic calibration passed:",len(suite),"fixtures,",len(raw),"replays")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest",type=Path,required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    for option in ("--offline","--dry-run","--live"):
        group.add_argument(option,action="store_true")
    args = parser.parse_args()
    m = json.loads(args.manifest.read_text())
    rows = list(matrix(m))
    if args.dry_run:
        print(json.dumps(dict(matrix=rows,runs=len(rows),limits=m["limits"],scenario=m["scenario"],
             spending="unknown: missing prices, usage and authorization",
             missing=[k for k,v in m.items() if v is None])))
    elif args.offline:
        sys.addaudithook(offline)
        smoke(m,rows)
    else:
        parser.error("Live disabled: no verified isolation, budget enforcement or authorized adapter")


if __name__=="__main__":
    main()

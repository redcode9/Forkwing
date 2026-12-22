"""Recompute the public README examples from the CLI and the disposable demo app."""
import json
import runpy
import subprocess
import sys
from pathlib import Path

from bench.demo.review import cases, review_case

ROOT = Path(__file__).resolve().parents[2]


def helper(command, request):
    output = subprocess.check_output(
        [sys.executable, ROOT / "skills/forkwing/scripts/forkwing.py", command],
        input=json.dumps(request).encode(), cwd=ROOT)
    return json.loads(output)


def decisions():
    state = json.loads((ROOT / "tests/fixtures/state.json").read_text())

    def plan():
        return [[item["action"], item["task"]] for item in helper("decide", state)["actions"]]

    separate = plan()
    for node in state["plan"]["nodes"]:
        if node["id"] in ("api", "ui"):
            node["writes"].append("orders.py")
    shared = plan()
    state["states"]["api"] = "running"
    waiting = plan()
    state["states"]["api"] = "verified"
    return dict(separate=separate, shared=shared, running=waiting, verified=plan())


def request(app, user, path):
    status = []
    data = b"".join(app(dict(REMOTE_USER=user, PATH_INFO=path),
                        lambda code, headers: status.append(code)))
    return status[0], data.decode()


def access():
    result = {}
    with cases() as examples:
        for case in examples:
            if case["name"] not in ("authorization bypass", "csv"):
                continue
            app = runpy.run_path(str(case["root"] / "orders.py"))["app"]
            result[case["name"]] = dict(
                revision=case["candidate"], passed=review_case(case)["passed"],
                visible="orders.csv" in request(app, "ben", "/orders")[1],
                admin=request(app, "ada", "/orders.csv"),
                regular=request(app, "ben", "/orders.csv"))
    return result


def retry():
    ledger = json.loads((ROOT / "tests/fixtures/ledger.json").read_text())
    complete = helper("explain", ledger)
    del ledger["events"][2]
    return dict(complete=complete, gap=helper("explain", ledger))


if __name__ == "__main__":
    print(json.dumps(dict(plan=decisions(), access=access(), retry=retry()), indent=2))

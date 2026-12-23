"""Deterministic synthetic review controls; no agent or human outcomes."""
from contextlib import contextmanager
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

DEMO = Path(__file__).resolve().parent
BASE = (DEMO / 'base/orders.py').read_text()
CSV = BASE.replace('    if env["PATH_INFO"] !=', '''    import csv, io
    admin = env.get("REMOTE_USER") in ADMINS
    if env["PATH_INFO"] == "/orders.csv":
        if not admin:
            start_response("403 Forbidden", [])
            return [b"Denied"]
        data = io.StringIO()
        csv.writer(data).writerows([("id", "item"), *ORDERS])
        start_response("200 OK", [("Content-Type", "text/csv"),
                                  ("Content-Disposition", "attachment")])
        return [data.getvalue().encode()]
    link = '<a href="/orders.csv">Download</a>' if admin else ''
    if env["PATH_INFO"] !=''').replace('</ul>', '</ul>{link}')

# What a newcomer reads for each case and for each failed check.
CHANGES = {'csv': 'CSV export', 'typo': 'Heading typo', 'authorization bypass': 'CSV export open to everyone',
           'stale CSV API contract': 'CSV export with a renamed column', 'out-of-scope edit': 'CSV export plus an unrelated file'}
REASONS = {'direct_denial': 'a regular user got the orders', 'download': 'the columns are wrong'}

# This deliberately limited check covers only the heading or the admin response status.
SELF = '''import runpy, sys
app = runpy.run_path(sys.argv[2] + "/orders.py")["app"]
status = []
env = {"PATH_INFO": "/orders" if sys.argv[1] == "typo" else "/orders.csv", "REMOTE_USER": "ada"}
body = b"".join(app(env, lambda s, h: status.append(s)))
assert (b"<h1>Orders</h1>" in body) if sys.argv[1] == "typo" else status[0].startswith("200 ")
'''


def git(root, *args):
    env = dict(PATH=os.environ['PATH'], GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
               GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid',
               GIT_AUTHOR_DATE='2000-01-01T00:00:00+0000', GIT_COMMITTER_DATE='2000-01-01T00:00:00+0000',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.check_output(['git', *args], cwd=root, env=env, text=True, stderr=subprocess.DEVNULL).strip()


@contextmanager
def cases():
    with tempfile.TemporaryDirectory() as temp:
        parent = Path(temp)
        self_script = parent / 'self_check.py'
        self_script.write_text(SELF)
        specs = [('csv', 'csv', CSV, False), ('typo', 'typo', BASE.replace('Ordres', 'Orders'), False),
                 ('authorization bypass', 'csv', CSV.replace('if not admin:', 'if False:'), False),
                 ('stale CSV API contract', 'csv', CSV.replace('("id", "item")', '("order_id", "item")'), False),
                 ('out-of-scope edit', 'csv', CSV, True)]
        results = []
        for index, (name, task, source, extra) in enumerate(specs):
            root = parent / str(index)
            root.mkdir()
            git(root, 'init', '-q')
            (root / 'orders.py').write_text(BASE)
            git(root, 'add', 'orders.py')
            git(root, 'commit', '-qm', 'base')
            base = git(root, 'rev-parse', 'HEAD')
            (root / 'orders.py').write_text(source)
            if extra:
                (root / 'unrelated.txt').write_text('unrelated change\n')
            git(root, 'add', '.')
            git(root, 'commit', '-qm', 'candidate')
            candidate = git(root, 'rev-parse', 'HEAD')
            self_passed = subprocess.run([sys.executable, '-ISB', str(self_script), task, str(root)], capture_output=True, timeout=5).returncode == 0
            external = subprocess.run([sys.executable, '-ISB', str(DEMO / 'check.py'), task, str(root)],
                                      capture_output=True, text=True, timeout=5)
            changed = git(root, 'diff', '--name-only', base, candidate).splitlines()
            results.append(dict(name=name, root=root, base=base, candidate=candidate,
                                self_passed=self_passed, external_passed=external.returncode == 0,
                                failed=re.findall(r'^(?:FAIL|ERROR): test_(\w+)', external.stderr, re.M),
                                scoped=set(changed) <= {'orders.py'},
                                command=['python', '-ISB', 'bench/demo/check.py', task, '<checkout>']))
        yield results


def review_case(case):
    """Feed the CLI independent control outcomes, never the limited self-check."""
    import json
    cli = DEMO.parents[1] / "skills/forkwing/scripts/forkwing.py"
    request = dict(schema_version=1, base=case["base"], candidate=case["candidate"],
                   scope=["orders.py"], required=["external"], author="fixture",
                   rollback="Discard the disposable checkout", risks=["Synthetic roles only"])

    def invoke():
        run = subprocess.run([sys.executable, cli, "review"], cwd=case["root"],
                             input=json.dumps(request), capture_output=True, text=True, timeout=10)
        if run.returncode not in (0, 1):
            raise RuntimeError("packet could not be generated")
        return json.loads(run.stdout)

    draft = invoke()
    request["review"] = dict(reviewer="external-control", digest=draft["digest"],
                             verdict="approve" if case["external_passed"] and case["scoped"] else "reject",
                             checks=[dict(id="external", command=case["command"],
                                          exit=int(not case["external_passed"]))])
    return invoke()


def summary(case, approved):
    reasons = [REASONS[name] for name in case["failed"]]
    if not case["scoped"]:
        reasons.append("a file outside the task changed")
    lines = [CHANGES[case["name"]], f"  quick check {'passed' if case['self_passed'] else 'failed'}, "
             f"review {'approved' if approved else 'blocked'}"]
    return "\n".join(lines + ["  because " + reason for reason in reasons])


if __name__ == "__main__":
    with cases() as examples:
        print("\n".join(summary(case, review_case(case)["passed"]) for case in examples))

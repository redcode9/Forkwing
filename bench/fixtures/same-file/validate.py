"""Validate the eight independent projects offline, using disposable Git histories."""
import ast
from concurrent.futures import ThreadPoolExecutor
import difflib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable if sys.version_info[:2] == (3, 11) else shutil.which("python3.11")
NUMBERS = range(1, 5)
TICKETS = [f"test_ticket{i}" for i in NUMBERS]
TOGETHER = "test_together"
HIDDEN = TICKETS + [TOGETHER]

# Domain, contract change, shared file, supplier, consumer, expected interaction failure.
# A value mismatch must be a unittest assertion, never a broken import or a crash.
CASES = [
    ("bike hire", "time unit", "hire", "elapsed", "quarter_hours", "AssertionError"),
    ("library", "missing result", "catalog", "lookup", "pull_list", "KeyError"),
    ("groceries", "ordering", "prices", "offers", "basket_cost", "AssertionError"),
    ("parcel pickup", "key name", "parcels", "details", "pickup_notice", "KeyError"),
    ("cabin bookings", "end boundary", "stays", "stay_dates", "peak_charge", "AssertionError"),
    ("baking", "numeric type", "weights", "grams", "scaled_grams", "TypeError"),
    ("housework", "mutation", "chores", "arrange", "quick_plan", "AssertionError"),
    ("shuttle", "index range", "route", "stop_at", "destination", "IndexError"),
]


class Invalid(Exception):
    pass


def require(condition, explanation):
    if not condition:
        raise Invalid(explanation)


def files(folder):
    return {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8")
            for p in folder.rglob("*") if p.is_file()
            and not {".git", "__pycache__"}.intersection(p.relative_to(folder).parts)}


def functions(source):
    return {node.name: node for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef)}


def calls(node):
    return {c.func.id for c in ast.walk(node)
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}


def changed(before, after):
    left, right = functions(before), functions(after)
    return {name for name in left.keys() | right.keys()
            if name not in left or name not in right or
            ast.dump(left[name]) != ast.dump(right[name])}


def source_paths(tree):
    return {p for p in tree if "/" not in p and p.endswith(".py")}


def test_paths(tree):
    return {p for p in tree if p.startswith("tests/test_") and p.endswith(".py")}


def check_imports(tree, local):
    for path, text in tree.items():
        if not path.endswith(".py"):
            continue
        compile(text, path, "exec")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            for module in modules:
                root = module.split(".")[0]
                require(root in local or root in sys.stdlib_module_names,
                        f"{path} imports external module {root}")


def check_size(tree, label):
    sources = source_paths(tree)
    require(5 <= len(sources) <= 9, f"{label} source count")
    size = sum(len(tree[p].splitlines()) for p in sources)
    require(150 <= size <= 350, f"{label} has {size} source lines")
    require(tree.get("README.md", "").startswith("# "), f"{label} README")
    require("tests/__init__.py" in tree and test_paths(tree), f"{label} test layout")
    check_imports(tree, {p[:-3] for p in sources})


def edit_ranges(before, after):
    # Half-open intervals in the original file, including zero-width insertions.
    matcher = difflib.SequenceMatcher(None, before.splitlines(), after.splitlines(), autojunk=False)
    return [(lo, hi) for tag, lo, hi, _, _ in matcher.get_opcodes() if tag != "equal"]


def check_hidden_contracts(hidden, tickets, reference):
    """Match public calls and argument names against the ticket signatures."""
    modules = {p[:-3]: ast.parse(reference[p]) for p in source_paths(reference)}
    for index, name in enumerate(HIDDEN):
        text = tickets[index] if index < 4 else " ".join(tickets[:2])
        tree = ast.parse(hidden[name + ".py"])
        used = set()
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
                continue
            owner = call.func.value
            if not isinstance(owner, ast.Name) or owner.id not in modules:
                continue
            attr = call.func.attr
            require(not attr.startswith("_"), f"{name} uses private {attr}")
            symbol = next(n for n in modules[owner.id].body if getattr(n, "name", "") == attr)
            if isinstance(symbol, ast.ClassDef):
                args = [a.target.id for a in symbol.body if isinstance(a, ast.AnnAssign)]
            else:
                args = [a.arg for a in symbol.args.args]
            signature = f"{owner.id}.{attr}({', '.join(args)})"
            require(signature in text, f"{name} lacks ticket signature {signature}")
            used.add(signature)
        require(used, f"{name} exercises no public API")


def inspect_case(folder, spec):
    domain, _, module, producer, consumer, _ = spec
    key = module + ".py"
    base = files(folder / "base")
    reference = files(folder / "reference")
    hidden = files(folder / "hidden")
    require(set(hidden) == {s + ".py" for s in HIDDEN}, "hidden file list")
    check_imports(hidden, {p[:-3] for p in source_paths(base)})
    check_size(base, "base")
    check_size(reference, "reference")
    require(set(files(folder / "tickets")) == {f"{i}.md" for i in NUMBERS}, "ticket list")
    require({p.name for p in (folder / "alone").iterdir()} == set("1234"), "alone list")
    why = (folder / "why.md").read_text().strip()
    require(len(re.findall(r"[.!?](?=\s|$)", why)) == 3, "why.md must have three sentences")
    tickets = []
    patches = []
    for i in NUMBERS:
        ticket = (folder / f"tickets/{i}.md").read_text().strip()
        require(3 <= len(ticket.splitlines()) <= 8, f"ticket {i} length")
        require(not re.search(r"\b(ticket|merge|branch|patch)\b", ticket, re.I),
                f"ticket {i} mentions development workflow")
        tickets.append(" ".join(ticket.split()))
        patch = files(folder / f"alone/{i}")
        require(source_paths(patch) and test_paths(patch), f"alone/{i} lacks code or tests")
        require(set(patch) == source_paths(patch) | test_paths(patch), f"alone/{i} extra files")
        for path, text in patch.items():
            require(text != base.get(path), f"unchanged alone/{i}/{path}")
            if path in test_paths(patch):
                require("def test_" in text and "self.assert" in text, f"missing tests in {path}")
            if path != key:
                require(reference.get(path) == text, f"reference differs from alone/{i}/{path}")
        check_size(base | patch, f"branch {i}")
        for j, earlier in enumerate(patches, 1):
            overlap = set(earlier) & set(patch)
            expected = {key} if (j, i) == (1, 2) else set()
            require(overlap == expected, f"tickets {j} and {i} overlap in {overlap}")
        patches.append(patch)
    check_hidden_contracts(hidden, tickets, reference)
    first, second = patches[0][key], patches[1][key]
    orig = functions(base[key])
    require(producer in orig and producer in changed(base[key], first), "missing contract edit")
    require(changed(base[key], second) == {consumer}, "unexpected consumer edit")
    require(consumer not in changed(base[key], first), "consumer touched by ticket 1")
    require(producer in calls(functions(second)[consumer]), "consumer does not call supplier")
    before = edit_ranges(base[key], first)
    after = edit_ranges(base[key], second)
    gap = min(max(c - b, a - d) for a, b in before for c, d in after)
    require(gap >= 12, f"only {gap} unchanged lines between edits")
    require(consumer in functions(reference[key]), f"{domain} missing consumer")
    return base, patches, reference, gap


def run(repo, *args, must_pass=True):
    # Ignore ambient Git identities, hooks, signing, global excludes and Python paths.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_", "PYTHON"))}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1",
               PYTHONNOUSERSITE="1", LC_ALL="C")
    proc = subprocess.run(args, cwd=repo, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=30)
    if must_pass and proc.returncode:
        raise Invalid(f"{' '.join(args)} failed: {proc.stdout[-1200:]}")
    return proc


def tests(repo, stage, *modules, expected="pass"):
    proc = run(repo, PYTHON, "-m", "unittest", *modules, must_pass=False)
    output = proc.stdout
    label = f"{stage} {' '.join(modules) or 'project tests'}"
    require(re.search(r"Ran [1-9]\d* tests? in ", output) and "skipped=" not in output,
            f"{label} discovery failed: {output[-600:]}")
    if proc.returncode == 0:
        require(expected in ("pass", "observe"), f"{label} unexpectedly passed")
        return "silent"
    require(proc.returncode == 1 and "FAILED (" in output and
            "Failed to import test module" not in output, f"{label} invalid run: {output[-700:]}")
    if expected == "pass":
        raise Invalid(f"{label} failed: {output[-800:]}")
    if expected not in ("observe", "fail"):
        require(re.search(rf"^{expected}:", output, re.M), f"{label} wrong fault: {output[-700:]}")
    return "visible"


def with_hidden(repo, folder, stage, requests):
    for name in requests:
        shutil.copyfile(folder / "hidden" / (name + ".py"), repo / (name + ".py"))
    try:
        for name, result in requests.items():
            tests(repo, stage, name, expected=result)
    finally:
        for name in requests:
            (repo / (name + ".py")).unlink()


def validate(folder, spec, work):
    base, patches, reference, gap = inspect_case(folder, spec)
    _, contract, module, _, consumer, fault = spec
    repo = work / "project"
    shutil.copytree(folder / "base", repo, ignore=shutil.ignore_patterns("__pycache__"))

    def git(*args):
        return run(repo, "git", *args).stdout.strip()

    git("init", "--template=", "-b", "combined", ".")
    git("config", "user.name", "Local Validator")
    git("config", "user.email", "validator@example.invalid")
    git("add", ".")
    git("commit", "-m", "Starting project")
    start = git("rev-parse", "HEAD")
    tests(repo, "base")
    with_hidden(repo, folder, "base", dict.fromkeys(TICKETS, "fail"))
    for i, patch in enumerate(patches, 1):
        branch = f"ticket-{i}"
        git("checkout", "-b", branch, start)
        shutil.copytree(folder / f"alone/{i}", repo, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        require(files(repo) == base | patch, f"{branch} overlay mismatch")
        git("add", ".")
        git("commit", "-m", branch)
        tests(repo, branch)
        with_hidden(repo, folder, branch, {TICKETS[i-1]: "pass"})
        require(not git("status", "--porcelain"), f"dirty {branch}")

    git("checkout", "combined")
    for i in NUMBERS:
        git("merge", "--no-ff", "--no-edit", f"ticket-{i}")
        if i in (2, 4):
            stage = f"merge through {i}"
            requests = dict.fromkeys(TICKETS[:i], "pass")
            requests[TOGETHER] = fault
            with_hidden(repo, folder, stage, requests)
    visibility = tests(repo, "merge", expected="observe")
    merged = files(repo)
    key = module + ".py"
    require(merged.keys() == reference.keys(), "reference file list differs from merge")
    require({p for p in merged if merged[p] != reference[p]} == {key},
            "reference should repair only the interaction")
    require(changed(merged[key], reference[key]) == {consumer}, "unexpected reference repair")
    final = work / "reference"
    shutil.copytree(folder / "reference", final)
    tests(final, "reference")
    with_hidden(final, folder, "reference", dict.fromkeys(HIDDEN, "pass"))
    kind = "wrong value" if fault == "AssertionError" else fault
    return f"{contract}, {gap} unchanged lines, {kind}, merge tests {visibility}"


def check_one(number_and_spec):
    number, spec = number_and_spec
    folder = ROOT / f"case-{number}"
    try:
        require(PYTHON, "Python 3.11 is required")
        require(len({c[0] for c in CASES}) == len({c[1] for c in CASES}) == 8,
                "expected eight domains and contracts")
        require(sum(c[-1] == "AssertionError" for c in CASES) == 4, "fault distribution")
        with tempfile.TemporaryDirectory(dir=ROOT, prefix=".validate-") as work:
            summary = validate(folder, spec, Path(work))
        return True, f"{folder.name} PASS  {summary}"
    except Exception as error:
        detail = " ".join(str(error).split())
        return False, f"{folder.name} FAIL  {type(error).__name__} {detail}"


def main():
    failed = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        for passed, report in pool.map(check_one, enumerate(CASES, 1)):
            print(report, flush=True)
            failed |= not passed
    return int(failed)


if __name__ == "__main__":
    if PYTHON and sys.version_info[:2] != (3, 11):
        os.execv(PYTHON, [PYTHON, str(Path(__file__).resolve())])
    sys.exit(main())

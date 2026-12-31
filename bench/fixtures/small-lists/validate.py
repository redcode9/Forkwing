"""Audit the eight offline projects with Python 3.11 and Node 20."""

import ast
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
COUNTS = (3, 3, 4, 4, 5, 5, 8, 8)
JS_CASES = {3, 6}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def find_node20():
    """A version manager's Node 20 may follow the system Node on PATH."""
    versions = []
    for directory in os.get_exec_path():
        node = shutil.which("node", path=directory)
        if not node:
            continue
        version = subprocess.check_output([node, "--version"], text=True, timeout=10).strip()
        if version.startswith("v20."):
            return os.path.abspath(node)
        versions.append(version)
    raise ValueError(f"expected Node 20 on PATH, found {', '.join(versions) or 'no Node'}")


def check_names(directory, expected):
    found = {p.name for p in directory.iterdir() if p.name != "__pycache__"}
    require(found == expected, f"{directory.name} unexpected or missing {sorted(found ^ expected)}")
    for name in expected:
        path = directory / name
        require(path.is_file() and path.read_text().strip(), f"missing or empty {path.name}")


def inspect_project(project, js):
    suffix = ".mjs" if js else ".py"
    readme = project / "README.md"
    require(readme.read_text().strip(), f"{project.name} empty README")
    sources = [p for p in project.rglob("*" + suffix)
               if "tests" not in p.relative_to(project).parts]
    for source in sources:
        require(source.read_text().strip(), f"{project.name} empty source {source.name}")
    lines = sum(len(p.read_text().splitlines()) for p in sources)
    require(5 <= len(sources) <= 12, f"{project.name} has {len(sources)} sources")
    require(200 <= lines <= 500, f"{project.name} has {lines} source lines")
    tests = {p.name: p.read_text() for p in (project / "tests").glob(
        "*.test.mjs" if js else "test*.py")}
    require(tests and all(body.strip() for body in tests.values()),
            f"{project.name} missing or empty project tests")
    if not js:
        require((project / "tests" / "__init__.py").is_file(),
                f"{project.name} needs tests/__init__.py for unittest discovery")
    return tests


def check_shared_function(base, ref, tickets):
    """Each Python case has a ticketed function called by an unchanged module."""
    def definitions(path):
        return {node.name: ast.dump(node) for node in ast.parse(path.read_text()).body
                if isinstance(node, ast.FunctionDef)}

    text = "\n".join(p.read_text() for p in tickets.glob("*.md"))
    changed = set()
    callers = set()
    for path in base.glob("*.py"):
        revised = ref / path.name
        if path.read_bytes() != revised.read_bytes():
            after = definitions(revised)
            for name, body in definitions(path).items():
                if name in after and body != after[name] and f"{path.stem}.{name}(" in text:
                    changed.add((path.stem, name))
            continue
        tree = ast.parse(path.read_text())
        calls = {node.func.id for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                callers.update((node.module, alias.name) for alias in node.names
                               if (alias.asname or alias.name) in calls)
    require(changed & callers, "no ticketed function with an unchanged external caller")


def run(project, node, extra=(), expect_pass=True):
    label = project.name + " " + (", ".join(p.name for p in extra) or "project tests")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".audit-") as work:
        dest = Path(work) / "project"
        shutil.copytree(project, dest, ignore=shutil.ignore_patterns("__pycache__"))
        for test in extra:
            require(not (dest / test.name).exists(), "test would overwrite " + test.name)
            shutil.copyfile(test, dest / test.name)
        command = ([node, "--test", "--test-reporter=tap"] if node else
                   [sys.executable, "-B", "-E", "-s", "-m", "unittest", "discover"])
        result = subprocess.run(command, cwd=dest, capture_output=True, text=True, timeout=30)
    log = result.stdout + result.stderr
    count = re.search(r"^# tests (\d+)" if node else r"^Ran (\d+) tests?", log, re.M)
    valid = count and int(count[1]) > 0
    if expect_pass:
        valid = valid and result.returncode == 0
        valid = valid and (re.search(r"^# pass " + count[1] + r"$", log, re.M)
                           if node else log.strip().endswith("OK"))
    else:
        valid = valid and result.returncode == 1 and extra[0].name in log
        valid = valid and ("not ok " in log if node else "FAILED (" in log)
        valid = valid and not re.search(r"SyntaxError|ModuleNotFoundError|ERR_MODULE_NOT_FOUND", log)
    if not valid:
        outcome = "pass" if expect_pass else "fail on the ticket"
        detail = " ".join(log.split())[-460:]
        raise ValueError(f"{label} should {outcome} (exit {result.returncode}) {detail}")
    return int(count[1])


def validate(number, total):
    case = ROOT / f"case-{number}"
    js = number in JS_CASES
    require(sys.version_info[:2] == (3, 11), "use Python 3.11")
    node = find_node20() if js else None

    tickets = case / "tickets"
    check_names(tickets, {f"{i}.md" for i in range(1, total + 1)})
    for ticket in tickets.glob("*.md"):
        require(2 <= len(ticket.read_text().strip().splitlines()) <= 8,
                f"{ticket.name} should have 2 to 8 lines")

    hidden = case / "hidden"
    keys = ["old"] + [f"ticket{i}" for i in range(1, total + 1)]
    files = [hidden / (f"{key}.test.mjs" if js else f"test_{key}.py") for key in keys]
    check_names(hidden, {p.name for p in files})
    base, ref = case / "base", case / "reference"
    base_tests = inspect_project(base, js)
    ref_tests = inspect_project(ref, js)
    require(base_tests != ref_tests, "unchanged project tests")
    for path in base.rglob("*"):
        relative = path.relative_to(base)
        if path.is_file() and "__pycache__" not in relative.parts:
            require((ref / relative).is_file(), f"reference missing {relative}")
    if not js:
        check_shared_function(base, ref, tickets)
    base_count = run(base, node)
    ref_count = run(ref, node)
    require(ref_count >= base_count + total, "expected a new project test for each ticket")
    old_count = run(base, node, files[:1]) - base_count
    require(old_count > 0, "old tests were not discovered")
    require(run(ref, node, files[:1]) == ref_count + old_count, "old tests missing on reference")
    combined = ref_count + old_count
    for test in files[1:]:
        on_base = run(base, node, [test], expect_pass=False) - base_count
        added = run(ref, node, [test]) - ref_count
        require(added > 0, f"{test.name} not discovered on reference")
        require(on_base == added, f"{test.name} discovered different test counts")
        combined += added
    require(run(ref, node, files) == combined, "combined reference suite lost tests")


def main():
    failed = False
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(validate, number, total) for number, total in enumerate(COUNTS, 1)]
        for number, job in enumerate(jobs, 1):
            try:
                job.result()
            except Exception as exc:
                failed = True
                print(f"case-{number} FAIL {' '.join(str(exc).split())}", flush=True)
            else:
                total = COUNTS[number - 1]
                print(f"case-{number} PASS  {total} tickets, project and compatibility tests", flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

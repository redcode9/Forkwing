"""Check the project layout and run the public and hidden test matrix offline."""

import ast
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
COUNTS = (3, 4, 5, 6, 7, 8, 10, 12)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_names(directory, expected):
    actual = {p.name for p in directory.iterdir() if p.name != "__pycache__"}
    require(actual == expected, f"{directory.name}: missing {sorted(expected - actual)}, "
            f"unexpected {sorted(actual - expected)}")


def project_info(project, js):
    readme = project / "README.md"
    require(readme.read_text().strip(), f"empty {readme}")
    suffix = ".mjs" if js else ".py"
    sources = [p for p in project.rglob("*" + suffix)
               if "tests" not in p.relative_to(project).parts]
    lines = sum(len(p.read_text().splitlines()) for p in sources)
    require(5 <= len(sources) <= 12, f"{project.name}: {len(sources)} sources")
    require(200 <= lines <= 500, f"{project.name}: {lines} source lines")
    tests = {p.name: p.read_text() for p in (project / "tests").glob(
        "*.test.mjs" if js else "test_*.py")}
    require(tests, f"{project.name}: no public tests")
    return lines, tests


def definitions(project, js):
    """Index the functions in these flat modules, including Python methods."""
    functions = {}
    for path in project.glob("*.mjs" if js else "*.py"):
        source = path.read_text()
        if js:
            # Exported functions here close with a brace in column one.
            pattern = r"^export function (\w+)\(([^)]*)\) \{.*?^\}"
            for match in re.finditer(pattern, source, re.M | re.S):
                functions[path.name, match[1]] = (match[2], match[0])
        else:
            lines = source.splitlines()
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.FunctionDef):
                    body = "\n".join(lines[node.lineno - 1:node.end_lineno])
                    args = body.split("(", 1)[1].split(")", 1)[0].removeprefix("self, ")
                    functions[path.name, node.name] = (args, body)
    return functions


def check_changes(directory, js, hidden):
    """Each reference implements one small public function per ticket."""
    base = directory / "base"
    before = definitions(base, js)
    after = definitions(directory / "reference", js)
    require(before.keys() <= after.keys(), "missing original functions")
    changes = {key: value for key, value in after.items() if before.get(key) != value}
    require(len(changes) == len(hidden), "unexpected number of changed functions")
    files = set()
    shared = False
    for i, test_file in enumerate(hidden, 1):
        ticket = (directory / "tickets" / f"{i}.md").read_text()
        test = (directory / "hidden" / test_file).read_text()
        matches = [key for key, (args, _) in changes.items()
                   if f"{key[1]}({args})" in ticket and f"{key[1]}(" in test]
        require(len(matches) == 1, f"ticket {i}: check function signature and test")
        key = matches[0]
        filename, name = key
        files.add(filename)
        _, body = changes.pop(key)
        require(len(body.splitlines()) <= 40, f"ticket {i}: oversized function")
        if key in before:
            module = Path(filename).stem
            for other in base.glob("*.mjs" if js else "*.py"):
                if other.name == filename:
                    continue
                source = other.read_text()
                imported = f'from "./{filename}"' if js else f"from {module} import"
                if imported in source and re.search(rf"\b{name}\(", source):
                    shared = True
    require(shared, "no changed function with an external caller")
    require(1 < len(files) < len(hidden), "expected independent and same-file changes")


def run_tests(work, js, label, filename=None, *, expect_failure=False):
    if js:
        command = ["node", "--test", "--test-reporter=tap"]
    else:
        command = [sys.executable, "-B", "-E", "-s", "-m", "unittest"]
    if filename:
        command.append(filename)
    elif not js:
        command.append("discover")
    env = os.environ.copy()
    for key in ("NODE_OPTIONS", "NODE_PATH", "NODE_TEST_CONTEXT"):
        env.pop(key, None)
    result = subprocess.run(command, cwd=work, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=30, env=env)
    output = result.stdout
    if js:
        ran = re.search(r"^# tests [1-9]\d*$", output, re.M)
        failed = re.search(r"^# fail [1-9]\d*$", output, re.M)
        skipped = re.search(r"^# (skipped|todo|cancelled) [1-9]", output, re.M)
        loaded = "testCodeFailure" in output
    else:
        ran = re.search(r"^Ran [1-9]\d* tests? in ", output, re.M)
        failed = "FAILED (" in output
        skipped = "skipped=" in output or "expected failures=" in output
        loaded = "_FailedTest" not in output
    if expect_failure:
        valid = result.returncode == 1 and failed and loaded
    else:
        valid = result.returncode == 0 and not failed
    if not (ran and not skipped and valid):
        reason = "expected failure" if expect_failure else "expected pass"
        detail = " ".join(output.split())
        raise ValueError(f"{label} {reason}: {detail[:600]}")


def validate(number, count):
    directory = ROOT / f"case-{number}"
    js = number > 6
    require(sys.version_info[:2] == (3, 11), "run with Python 3.11")
    if js:
        version = subprocess.check_output(["node", "--version"], text=True).strip()
        require(version.startswith("v20."), f"need Node 20, found {version}")
    check_names(directory, {"base", "reference", "hidden", "tickets"})
    tickets = [str(i) for i in range(1, count + 1)]
    check_names(directory / "tickets", {f"{i}.md" for i in tickets})
    for i in tickets:
        ticket = (directory / "tickets" / f"{i}.md").read_text()
        require(2 <= len(ticket.strip().splitlines()) <= 8, f"ticket {i} length")
    old = "old.test.mjs" if js else "test_old.py"
    hidden = [f"ticket{i}.test.mjs" if js else f"test_ticket{i}.py" for i in tickets]
    check_names(directory / "hidden", {old, *hidden})
    base_lines, base_tests = project_info(directory / "base", js)
    ref_lines, ref_tests = project_info(directory / "reference", js)
    require(base_tests != ref_tests, "reference public tests unchanged")
    check_changes(directory, js, hidden)

    # A clean root for every run prevents stray tests and state from leaking.
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".validate-") as temp:
        def check(version, files=(), individual=False, original_tests=False):
            work = Path(temp) / "project"
            shutil.copytree(directory / version, work,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            if original_tests:
                shutil.rmtree(work / "tests")
                shutil.copytree(directory / "base" / "tests", work / "tests")
            for name in files:
                require(not (work / name).exists(), f"test collision: {name}")
                shutil.copyfile(directory / "hidden" / name, work / name)
            single = files[0] if individual else None
            label = version + " " + (single or ("combined" if files else "public"))
            if original_tests:
                label += " with base tests"
            run_tests(work, js, label, single,
                      expect_failure=version == "base" and single in hidden)
            shutil.rmtree(work)

        for version in ("base", "reference"):
            check(version)
            for name in [old, *hidden]:
                check(version, [name], individual=True)
        check("reference", original_tests=True)
        check("reference", [old, *hidden])
    return f"{count} tickets, {base_lines}/{ref_lines} source lines, public and hidden checks passed"


def main():
    status = 0
    for number, count in enumerate(COUNTS, 1):
        try:
            report = "PASS " + validate(number, count)
        except Exception as error:
            report = "FAIL " + " ".join(str(error).split())
            status = 1
        print(f"case-{number} {report}", flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main())

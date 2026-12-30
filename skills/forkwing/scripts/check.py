#!/usr/bin/env python3
"""Run test commands now and on the base commit, and say which failures are new.

Examples:
  check.py "cd api && python3 -m pytest -q" "cd web && npm test"
  check.py --task 03 "cd api && python3 -m pytest -q tests/test_a.py"
  check.py --all --allow api --allow web
  check.py --env PYTHONPATH lib -- "python3 -m pytest -q tests"

Commands run in the shell with your rights. Give one check per command
(cargo needs --no-fail-fast). --all repeats each task's last test and latest
command. Without --task, also check related Python, JavaScript and Go tests.
For a wrapper use e.g. --runner unittest "make test".

CLEAN or OK (0): no new failure in scope. INCOMPLETE (3): skipped tests.
PROBLEMS (1): failure. INCOMPLETE (1): missing command, result or search.
Exit 2 means wrong use. The stop hook calls --gate and gets 2 when
the joint check is missing, failed or out of date. Python 3.9+, Linux or macOS.
"""
import argparse
import ast
import contextlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
import hashlib
from itertools import zip_longest
import json
from operator import itemgetter
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

DEPENDENCIES = ('node_modules', '.venv', 'venv', 'vendor', 'bower_components')
NOISE = re.compile(r'(^|/)(__pycache__|\.pytest_cache|node_modules|\.venv)(/|$)|\.pyc$')
MISSING = re.compile(r'(?i)no such file|ENOENT|cannot find (module|package)|no module named|command not found|'
                     r'could not (resolve|connect)|ECONNREFUSED|connection refused|does not exist|not a git repo')
REASON = re.compile(r'^E  |^\s*\S*(Error|Exception)\b.*:|^\s*error: |^\s*(Expected|Received|left|right)\b|panicked at|^\s+\S+\.go:\d+: ')
QT = re.compile(r'\S+:\d+: Failure: Qt messages with level \w+ or above')  # pytest-qt fails a test because of messages
SECTION = re.compile(r'-+ Captured \S.* -+$|=+ (short test summary info|ERRORS|FAILURES|PASSES|warnings summary|slowest .*|.* in [\d.]+s.*) =+$')
TITLE = re.compile(r'_+ .+ _+$')
PROGRESS = re.compile(r'[.FEsxX]*\.[.FEsxX]*( +\[ *\d+%\])?| +\[ *\d+%\]|[FE]|')
HEADER = re.compile(r'_+ .+ _+$|\s*(✖ |● |---- .* stdout ----|--- FAIL: |not ok \d+ - |FAIL\s+\S+\.[cm]?[jt]sx?\b)')
SUMMARY = re.compile(r'=+ short test summary info =+|(?:#|ℹ) tests \d+|Tests:\s+.*total|\s*Test Files\s+\d+|test result: |FAIL$')
CODE = re.compile(r'\.(py|go|[cm]?[jt]sx?|vue|svelte)$')
SOURCE = re.compile(CODE.pattern + r'|\.(rs|rb|php|java|kt|swift|cs|c|cc|cpp|h|hpp|scala|dart|sh|sql|html|css)$')
TEST = re.compile(r'_test\.go$|(^|/)(tests?|test_[^/]*|[^/]*_test)\.py$|(^|/)(__tests__/.*|test-[^/]*|[^/]*[._-](test|spec))\.[cm]?[jt]sx?$')
WORD = re.compile(r'''(?:[^\s'"\\]|'[^']*'|"(?:\\.|[^"\\])*"|\\.)+''')
RUNNER = re.compile(r'(?:^|[\s/])(-m pytest|pytest|py\.test|-m unittest|jest|vitest|mocha|ava|node(?=.*\s--test\b)|bun test)(?=\s|$)')
RUNNERS = dict(pytest='python3 -m pytest', unittest='python3 -m unittest', node='node --test',
               jest='jest', vitest='vitest run', mocha='mocha', ava='ava', go='go test')
# Unknown options such as --junitxml could overwrite a test file.
BEFORE = re.compile(r"\w+=.*|env|export|source|\.|&&|\S*activate|(\S*/)?python[\d.]*|-[BEIsSu]+|-m|npx|bunx|pnpm|yarn|bun|npm|"
                    r"uv|poetry|pipenv|pdm|run|exec")
FLAGS = re.compile(r"-[qvslbi]+|-r\w+|-[nW]\w\S*|--|--(no-header|no-summary|disable-warnings|no-cov|quiet|verbose|showlocals|silent|ci|"
                   r"runInBand|no-cache|no-coverage|colors?|forceExit|passWithNoTests|detectOpenHandles|run|exit|no-warnings|test|"
                   r"strict[\w-]*|experimental-(vm-modules|strip-types|test-coverage))|--(tb|color|timeout|import-mode|asyncio-mode|show-capture|capture|durations|"
                   r"log-level|verbosity|dist|reporter|maxWorkers|environment|pool|test-concurrency|test-reporter)=[\w.-]+")
VALUED = dict.fromkeys(('pytest', 'py.test'), {'-c', '-p', '-n', '-o', '-r', '-W', '--tb', '--timeout', '--color', '--rootdir', '--confcutdir',
                                                '--import-mode'})
VALUED.update(node={'--import', '--require', '-r', '--loader'}, mocha={'--require', '-r', '--timeout', '--config'},
              jest={'-c', '--config'}, vitest={'-c', '--config', '--reporter'})
FAST = re.compile(r'-[qvslbi]*[xf][qvslbixf]*|--(?:exitfirst|failfast|bail|maxfail)(?:=\w+)?')
DROPPED = re.compile(r"--coverage|--(cov|junit|html|json|coverage|outputFile)[\w.-]*=\S+")
FILTERS = {'-k', '-t', '-g', '-m', '--testNamePattern', '--test-name-pattern', '--grep', '--deselect', '--ignore', '--lf', '--last-failed'}
# These may touch real services.
APART = re.compile(r'(?i)(^|[/_.-])(e2e(tests?)?|end[_-]?(2|to)[_-]?end|integration|functional|acceptance|smoke|live)([/_.-]|$)'
                   r'|(^|/)(bench(es|marks?)?|cypress|playwright)(/|$)')
MARKED = re.compile(r'(?i)\bmark\.\w*(e2e|end_?(2|to)_?end|benchmark|integration|functional|acceptance|smoke|live|network|external)')
PLACE = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
         'GIT_NAMESPACE', 'GIT_PREFIX', 'GIT_DEFAULT_REF_FORMAT')  # they point Git to the real repository
PYTHON = ('pytest', 'py.test', 'unittest')
MOST = 40  # related test files to run in each project
RELATED = 60  # seconds for the related batches on each version
BASH = shutil.which('bash')
running, stopping, lock = set(), threading.Event(), threading.Lock()


def cut(text, width=150):
    return text if len(text) <= width else text[:width - 3] + '...'


def some(items, most=8):
    return ', '.join(cut(i, 100) for i in items[:most]) + (f' (+{len(items) - most} more)' if len(items) > most else '')


def start_tracked(command, **options):
    with lock:
        if stopping.is_set():
            raise OSError('stopped')
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, **options)
        running.add(process.pid)
    return process


def finish(process, timeout=None):
    out = process.communicate(timeout=timeout)[0]
    with lock:
        running.discard(process.pid)
    return process.returncode, out


def stop():
    with lock:
        stopping.set()
        for pid in running:
            kill(pid)
            with contextlib.suppress(ProcessLookupError):  # a search has no process group of its own
                os.kill(pid, signal.SIGKILL)


PLAIN = [w for part in ('ui', 'grep', 'diff') for w in ('-c', f'color.{part}=false')]  # colors would hide names


def git(root, *args, **env):
    status, out = finish(start_tracked(['git', '--no-optional-locks', '-c', 'submodule.recurse=false', *PLAIN, '-C', str(root), *args],
                                       env=dict(os.environ, **env), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL))
    return None if status else os.fsdecode(out)


def go_report(text, status, expected):
    """Only trust a complete go test -json stream. A package can fail before its tests start."""
    invalid = dict(failed={}, broken=set(), seen=True, ran=0, stopped=True, unnamed=1, invalid=True)
    running, done, passed, broken, bad = {}, set(), set(), set(), set()
    tested, skipped = set(), 0
    errors, builds, used, failed, messages, counts = {}, set(), set(), {}, {}, {}
    for line in text.splitlines():
        if line == 'FAIL' and bad and not running:
            continue
        try:
            event = json.loads(line)
        except (ValueError, RecursionError):
            return invalid
        if not isinstance(event, dict):
            return invalid
        action, pkg, test, output, build, cause = (event.get(k, '') for k in
            ('Action', 'Package', 'Test', 'Output', 'ImportPath', 'FailedBuild'))
        if not all(isinstance(s, str) for s in (action, pkg, test, output, build, cause)):
            return invalid
        msg = output.strip()
        if re.search(r'^(fatal error:|SIG[A-Z]+\b|runtime:|go:)|signal: |internal compiler error|out of memory|test timed out|panic: timeout', msg):
            return invalid
        if action == 'build-output' and build and msg and build not in builds:
            if not msg.startswith('#'):
                errors.setdefault(build, []).append(output.rstrip('\n'))
            continue
        if action == 'build-fail' and build in errors and build not in builds:
            builds.add(build)
            continue
        name = f'{pkg} {test}'
        if action == 'run':
            counts[name] = counts.get(name, 0) + 1
        if counts.get(name, 0) > 1:
            name = f'{pkg} [{counts[name]}] {test}'
        if not pkg or pkg in done or cause and (action != 'fail' or test or cause not in builds):
            return invalid
        if action == 'start' and pkg not in running and not test:
            running[pkg] = set()
        elif pkg not in running:
            return invalid
        elif action == 'run' and test and test not in running[pkg]:
            tested.add(pkg)
            running[pkg].add(test)
            messages[name] = []
        elif action in ('output', 'pause', 'cont', 'bench'):
            if test and test not in running[pkg]:
                return invalid
            if msg.startswith('panic:'):
                if test not in running[pkg] or not msg[6:].strip():
                    return invalid
                broken.add(pkg)
                messages[name].append(output.rstrip('\n'))
                failed[name] = '\n'.join(messages[name])
                bad.add(pkg)
            elif msg.startswith('[signal SIG') and pkg not in broken:
                return invalid
            elif test in running[pkg] and not msg.startswith(('=== RUN ', '--- FAIL: ', '--- PASS: ', '--- SKIP: ')):
                messages[name].append(output.rstrip('\n'))
                if name in failed:
                    failed[name] = '\n'.join(messages[name])
        elif action in ('pass', 'fail', 'skip') and test in running[pkg]:
            skipped += action == 'skip'
            running[pkg].remove(test)
            if name in failed and action != 'fail':
                return invalid
            if action == 'fail':
                bad.add(pkg)
                failed.setdefault(name, '\n'.join(messages[name]))
            elif action == 'pass':
                passed.add(name)
        elif action in ('pass', 'fail', 'skip') and not test:
            if action == 'pass' and pkg not in tested:
                return invalid
            if cause:
                used.add(cause)
                failed[pkg] = '\n'.join(errors[cause])
                broken.add(pkg)
                bad.add(pkg)
            if (running[pkg] and pkg not in broken) or (action == 'fail') != (pkg in bad):
                return invalid
            del running[pkg]
            done.add(pkg)
        else:
            return invalid
    if running or builds != used or not done or expected and done != set(expected) or status is not None and status != int(bool(bad)):
        return invalid
    # A failed subtest also fails its parents. Keep a parent's own diagnostic, if any.
    for name in sorted(failed, reverse=True):
        while '/' in name.partition(' ')[2]:
            name = name.rsplit('/', 1)[0]
            if failed.get(name) == '':
                del failed[name]
    return dict(failed=failed, broken=broken, seen=True, ran=len(passed | failed.keys()), stopped=bool(broken),
                unnamed=0, skipped=skipped, packages=done, passed=passed)


def read(text, command, status=None, expected=()):
    if expected or re.search(r'\bgo\s+test\b.*\s-json\b', command) or re.search(r'(?m)^\{.*"Action":\s*"(start|build-output)"', text):
        return go_report(text, status, expected)
    failed, broken = {}, set()  # name: message; names that stand for a whole file or package
    reported, passed_files = set(), set()
    passed_tests, skips, skip_reasons = set(), [], []
    seen = stopped = False
    ran = claimed = skipped = deselected = 0

    def total(line, *words):
        return sum(int(n) for n, word in re.findall(r'(\d+) (\w+)', line) if word in words)

    def add(name, message='', whole=False):
        failed[name] = message or failed.get(name, '')
        if whole:
            broken.add(name)

    lines = text.splitlines()
    summary, source, go, groups, last = False, '', [], [], ''
    go_text = bool(re.search(r'\bgo\s+test\b', command))
    repeats = False
    traces, partial = set(), set()
    vitest = any(re.match(r'\s*Test Files\s', x) for x in lines)
    for i, line in enumerate(lines):
        before, last = last, line.strip() or last
        # Ignore command echoes and tracebacks.
        if m := re.match(r'^(\S+\.py)::(.+) (PASSED|FAILED|XPASS|XFAIL|SKIPPED)\b', line):
            if m[3] == 'SKIPPED':
                skips.append(m[1] + '::' + m[2])
            else:
                reported.add(m[1])
                if m[3] == 'PASSED':
                    passed_tests.add((m[1], m[2].split('[')[0]))
        elif m := re.match(r'^SKIPPED \[(\d+)\] (.*)', line):
            skip_reasons.append((int(m[1]), re.sub(r'\.py:\d+:', '.py:', m[2])))
        elif m := re.match(r'^(\S+\.py) +[.FExX]+ +\[ *\d+%\]', line):
            reported.add(m[1])
        elif m := re.match(r'^(?:FAIL: |ERROR: )?(test\w*) \(([\w.]+?)\.(\w+)(?:\.\1)?\)(?: \.\.\. (\w+)|$)', line):
            path = m[2].replace('.', '/') + '.py'
            reported.add(path)
            if m[4] == 'ok':
                passed_tests.add((path, m[3] + '::' + m[1]))
        elif m := re.match(r'^\s*(?:PASS\s+|✓ +|ok \d+ - )(\S+\.[cm]?[jt]sx?)(?:\s|$)', line):
            passed_files.add(m[1])
        if line.strip() == '✖ failing tests:':
            repeats = True  # node --test lists its failures again, without their group
            continue
        if repeats and re.match(r'(> |▶|✔|ℹ|# )', line):
            repeats = False
        elif repeats and (m := re.match(r'✖ (.+?)(?: \([\d.]+m?s\))?$', line)):
            again = [n for n in failed if n.split(' > ')[-1] == m[1]]
            if again or before.startswith('test at '):
                continue
        summary = summary or 'short test summary info' in line
        if summary and (m := re.match(r'(FAILED|ERROR) (.+?)(?: - (.*))?$', line)):  # pytest
            add(m[2], m[3], '::' not in m[2])
            if '::' in m[2]:
                reported.add(m[2].split('::')[0])
        elif m := re.match(r'(?:=+ )?(\d+ (?:passed|failed|errors?|skipped|deselected|warnings?|x\w+)\b.*?'
                           r'|no tests ran) in [\d.]+s', line):
            seen = True
            ran += total(m[1], 'passed', 'failed', 'xfailed', 'xpassed')
            claimed += total(m[1], 'failed', 'error', 'errors')
            skipped += total(m[1], 'skipped')
            deselected += total(m[1], 'deselected')
        elif line.startswith('!!!'):
            stopped = True
        elif m := re.match(r'(?:FAIL|ERROR): (\S+ \(.*?\)(?: [\[(].*)?)$', line):  # unittest
            add(m[1], whole='_FailedTest' in line or line.split()[1].startswith('setUp'))
            end = next((j for j in range(i + 1, len(lines) - 1)
                        if re.fullmatch('[-=]{6,}', lines[j]) and re.match(r'Ran \d+ tests? in |(?:FAIL|ERROR): ', lines[j + 1])), i)
            start = next((j for j in range(i + 1, end) if lines[j].startswith('Traceback ')), end)
            traces.add(m[1])
            failed[m[1]] = '\n'.join(lines[start:end])
        elif m := re.match(r'Ran (\d+) tests? in ', line):
            seen, ran = True, ran + int(m[1])
        elif m := re.match(r'(?:OK|FAILED|NO TESTS RAN) \((.*)\)', line):
            counts = dict(re.findall(r'(?:^|, )(failures|errors|skipped)=(\d+)', m[1]))
            claimed += int(counts.get('failures', 0)) + int(counts.get('errors', 0))
            skipped += int(counts.get('skipped', 0))
            ran -= int(counts.get('skipped', 0))
        elif vitest and (m := re.match(r'\s*FAIL\s+(\S+)( > .*| \[ .* \])?$', line)):
            whole = not (m[2] or '').startswith(' >')
            add(m[1] if whole else m[1] + m[2], whole=whole)
        elif m := re.match(r'\s*(?:FAIL|PASS)\s+(\S+\.[cm]?[jt]sx?)\b', line):  # jest
            source = m[1]
            reported.add(source)
        elif (m := re.match(r'\s+● (.+)', line)) and source and m[1] != 'Console':
            whole = m[1].startswith('Test suite failed')
            add(source if whole else f'{source} > {m[1]}', whole=whole)
        elif (m := re.match(r'Tests:\s+(.*total)', line)) or vitest and (m := re.match(r'\s*Tests\s+(\d.*|no tests)', line)):
            skipped += total(m[1], 'skipped', 'pending')
            seen, ran = True, ran + total(m[1], 'passed', 'failed')
            claimed += total(m[1], 'failed')
        elif 'No tests found' in line:
            seen = True
        elif m := re.match(r'( *)(?:▶|# Subtest:) (.+?)(?: \([\d.]+m?s\))?$', line):  # node --test, a group begins
            groups = [g for g in groups if g[0] < len(m[1])] + [(len(m[1]), m[2])]
        elif (m := re.match(r'( *)(?:not ok \d+ -|✖) (.+?)(?: \([\d.]+m?s\))?$', line)) and not re.search(
                r'# (TODO|SKIP)', m[2]):
            add(' > '.join([g for depth, g in groups if depth < len(m[1])] + [m[2]]))
        elif m := re.match(r'(?:#|ℹ) (tests|fail|skipped) (\d+)', line):
            seen = True
            ran += int(m[2]) * dict(tests=1, fail=0, skipped=-1)[m[1]]
            claimed += int(m[2]) if m[1] == 'fail' else 0
            skipped += int(m[2]) if m[1] == 'skipped' else 0
        elif re.match(r'\s*--- SKIP: ', line):
            go_text = True
            skipped += 1
        elif m := re.match(r'\s*--- FAIL: (\S+)', line):  # go
            go.append(m[1])
        elif m := re.match(r'(ok|FAIL|\?)\s+(\S+)(?:\s+\[?(.*?)\]?)?$', line):
            if m[2].startswith(('example', 'command-line')) or re.match(r'\S+\.\S+/', m[2]) or go or '\t' in line:
                seen = go_text = True
                for name in go:
                    add(f'{m[2]} {name}')
                if 'failed' in (m[3] or ''):
                    add(f'{m[2]} [{m[3]}]', whole=True)
                ran += len(go) + (m[1] == 'ok' and 'no tests' not in line)
                go = []
        elif m := re.match(r'(?:test (\S+) \.\.\.|(\S+) ---) FAILED$', line):  # cargo, also with -q
            add(m[1] or m[2])
        elif m := re.match(r'test result: \w+\. (\d+) passed; (\d+) failed', line):
            seen, ran = True, ran + int(m[1]) + int(m[2])
            claimed += int(m[2])
        elif line.startswith('error: test failed, to rerun') and '--no-fail-fast' not in command:
            stopped = True
    if groups:  # a group fails with its test, so only the test counts
        failed = {n: x for n, x in failed.items() if not any(o.startswith(n + ' > ') for o in failed)}
    by_qt = failed and any(QT.match(line) for line in lines)
    titles = Counter(titled(n) for n in failed if '.py::' in n)
    headers = failed and [i for i, line in enumerate(lines) if HEADER.match(line) or SUMMARY.match(line)]
    for index, name in enumerate(failed):
        if name in traces:
            continue
        qt = qt_messages(name, lines, failed) if by_qt and index < 500 else None
        # A summary can be cut off. Without the body we cannot compare the failure.
        body = reasons(name, lines, headers) if index < 500 else ''
        if qt is not None:
            body = '\n'.join(qt)
        if not body or titles[titled(name)] > 1:
            partial.add(name)
        failed[name] = body if body.startswith('E  ') else '\n'.join(filter(None, (body, failed[name])))
    # A failure may stop a file halfway through.
    if status or failed or claimed:
        stopped |= any(FAST.fullmatch(unquote(w)) for w in WORD.findall(command))
    return dict(reported=passed_files if stopped else reported | passed_files, deselected=deselected,
                passed_tests=passed_tests, skips=sorted(skips), skip_reasons=sorted(skip_reasons),
                failed=failed, skipped=skipped, partial=partial, broken=broken, seen=seen, ran=ran, unnamed=max(0, claimed - len(failed)),
                stopped=stopped, go_text=go_text)


def reasons(name, lines, headers):
    """Keep whole diagnostic blocks, including continuation lines and repeated values."""
    leaf = re.split(r'::| > |(?<=\S) (?=\S+$)', name)[-1]
    blocks = []
    for i, end in zip(headers, headers[1:] + [len(lines)]):
        if TITLE.match(lines[i]) and ('.py::' in name or name.endswith('.py')):
            title = lines[i].strip('_').strip()
            if re.sub(r'^ERROR at (setup|teardown) of ', '', title) != titled(name).strip() and title != 'ERROR collecting ' + name:
                continue
            # Pytest prefixes the exception and its details with E. Keep unmarked
            # continuations, but stop at the location, warnings or captured output.
            error, continuing = [], False
            for line in lines[i + 1:end]:
                if SECTION.match(line):
                    break
                if line.startswith('E  '):
                    error.append(line)
                    continuing = True
                elif not line.strip() or re.match(r'.+:\d+: ', line):
                    continuing = False
                elif continuing:
                    error.append(line)
            if error:
                blocks.append('\n'.join(error))
            continue
        if leaf not in lines[i] or not HEADER.match(lines[i]):
            continue
        block = lines[i + 1:end]
        if any(REASON.search(line) for line in block):
            blocks.append('\n'.join(block))
    return '\n'.join(blocks)


def titled(name):
    head, bracket, rest = name.partition('[')
    return f"{'.'.join(head.split('::')[1:])}{bracket}{rest} "


def qt_messages(name, lines, names):
    """Return all Qt messages, [] for an unclear block or None for other failures."""
    title = titled(name)
    titles = {f' {title}', f' ERROR at setup of {title}', f' ERROR at teardown of {title}'}
    # The title has no file name. If another failing test shares it, the messages may belong to that one.
    found, failed, other = [], False, sum(titled(n) == title for n in names) > 1
    for i, line in enumerate(lines):
        if not (line.startswith('_') and line.strip('_') in titles):
            continue
        start = next((n for n in range(i + 1, min(i + 4, len(lines))) if QT.match(lines[n]) or TITLE.match(lines[n])), i)
        if not QT.match(lines[start]):
            other = True
            continue
        failed = True
        opening = lines[start + 1] if start + 1 < len(lines) else ''
        if not re.match(r'-+ Captured Qt messages -+$', opening):
            return []
        block = []
        for n in range(start + 2, len(lines)):
            below = lines[n]
            # pytest draws its lines as wide as the terminal, and wider only for a long test name
            if (SECTION.match(below) and len(below) == len(opening) or TITLE.match(below) and len(below) >= len(opening)
                    or re.match(r'-+ benchmark: \d+ tests -+$', below) and ''.join(lines[n + 1:n + 2]).startswith('Name (time in')):
                break
            block.append(below)
        else:
            return []
        if not any(re.match(r'=+ (FAILURES|ERRORS) =+$', x) for x in lines[:i]):  # pytest-instafail: the next tests follow
            while block and PROGRESS.fullmatch(block[-1].strip()):
                block.pop()
        found.append('\n'.join([lines[start], *block]) if block else '')
    return None if not failed else [] if other else found


def run(command, cwd, env, log, limit, root, expected=()):
    """Run one command in its own process group. A status of None means the time limit."""
    with log.open('wb') as out:
        # Keep a failure visible behind "| tail".
        shell = [BASH, '-o', 'pipefail', '-c', command] if BASH else ['/bin/sh', '-c', command]
        process = start_tracked(shell, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            status = process.wait(limit)
        except subprocess.TimeoutExpired:
            status = None
        with lock:  # also ends background processes that the command left behind
            kill(process.pid)
            running.discard(process.pid)
        process.wait()
    with log.open('rb') as stream:
        stream.seek(max(0, log.stat().st_size - 20_000_000))
        text = stream.read().decode('utf-8', 'replace')
    text = re.sub(r'\x1b\[[0-9;]*m', '', text).replace(str(root) + os.sep, '')
    if env.get('TMPDIR'):
        # A warning may wrap a temporary path after a hyphen.
        scratch = re.escape(env['TMPDIR'] + os.sep).replace(r'\-', '- ?')
        text = re.sub(scratch, '<tmp>/', text)
    denied = re.search(r'(?i)^(?=.*(?:not permitted|permission denied)).*?(' + re.escape(str(Path.home()))
                       + r'/[^\s\'":,()]+)', text, re.M)
    why = re.search(r'^(?:E {3}|ERROR: |\w*Error: ).*', text, re.M)
    tail = [cut(x.strip()) for x in text.splitlines() if x.strip()][-3:]
    missing = {plain(x.strip())[:300] for x in text.splitlines() if MISSING.search(x)}
    # npm and yarn print the script they run. It may join several commands.
    links = [x for script in re.findall(r'^(?:> \S+(?: \S+)?\n> |\$ )(.+)$', text, re.M) for x in operators(script)]
    if re.search(r'\b(npm|pnpm|yarn|bun)\b.*\s(-s|--silent)\b', command):
        links.append(';')  # the script is not printed
    return dict(read(text, command, status, expected), limit=limit, links=links, status=status, tail=tail, missing=missing, why=why and cut(why[0]), denied=denied and denied[1])


def kill(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def judge(now, old, new_file, links=(), no_base=None):
    status, failed = now['status'], now['failed']
    links = [*links, *now['links']]
    if status is None:
        return 'NOT RUN', ['stopped at the time limit (--timeout)', *now['tail']]
    if status in (126, 127) and not failed:
        return 'NOT RUN', ['the shell could not start it', *now['tail']]
    if now.get('invalid'):
        return 'UNKNOWN', ['Go not checked: incomplete or inconsistent go test report', *now['tail']]
    if now.get('go_text') and not failed:
        return 'UNKNOWN', ['Go not checked: use go test -json to see which tests ran', *now['tail']]
    if now['seen'] and now['ran'] <= 0 and not failed:
        return 'NOT RUN', ['ran no tests', *now['tail']]
    # A base run is a reference only if it passed or named what failed.
    usable = bool(old) and not old.get('invalid') and old['status'] is not None and (old['status'] == 0 or bool(old['failed']))
    why = [f'no base run: {no_base}'] if no_base else [] if usable or not old else [
        'the base run did not work: ' + (old['why'] or (old['tail'] or ['no output'])[-1])]
    if status == 0 and not failed and not now['unnamed']:
        if {';', '||'} & set(links) or '|' in links and not BASH:
            return 'UNKNOWN', ['the shell reports only the last part of this command: give one plain command per check']
        if not now['seen']:
            return 'OK', ['exit 0, test count unknown']
        return 'OK', [f"{now['ran']} test{'s' * (now['ran'] != 1)}"]
    if not failed:
        if usable and old['status'] == 0:
            return 'NEW FAIL', [f'exit {status}, passed before; no failing test name was read', *now['tail']]
        return 'UNKNOWN', [f'exit {status}, no failing test name was read, so old and new cannot be told apart',
                           *why, *now['tail']]
    new, unknown, before, other = [], [], [], []
    partial = now.get('partial', set()) | (old or {}).get('partial', set())
    # The copy may lack a local file or a service. Then a failure there says nothing about the old code.
    lacks = sorted(old['missing'] - now['missing']) if usable else []
    for name in failed:
        if usable and name in old['failed']:
            a, b = failed[name], old['failed'][name]
            same = name not in partial and plain(a) == plain(b)
            (before if not lacks and a and same else other).append(name)
        elif 'packages' in now:
            ran = usable and (name in old.get('passed', ()) or name in old.get('packages', set()) - old['broken'])
            (new if ran else unknown).append(name)
        elif new_file(name) or (usable and not old['stopped'] and not old['unnamed'] and not any(
                name.startswith(b.split(' (')[0]) or f"({b.split(' (')[0]}." in name for b in old['broken'])):
            new.append(name)
        else:
            unknown.append(name)
    detail = [f'new: {cut(n)}' + (' - ' + cut(failed[n].strip().split('\n')[-1], 80) if failed[n] else '') for n in new[:5]]
    if len(new) > 5:
        detail.append(f'new: {len(new) - 5} more, {len(new)} in total')
    if unknown:
        detail += [f'unknown whether new ({len(unknown)}): {some(unknown, 4)}', *why]
    for n in other:
        read_both = n not in partial and failed[n] and old['failed'][n]
        reason = 'failed before for another reason' if read_both else 'failed before too, but its error was not read'
        detail.append(f"{reason}: {n}")
        for label, message in [('now', failed[n]), ('before', old['failed'][n])]:
            detail.append(f"  {label}: " + (message or '(missing)').replace('\n', '\n      '))
    if other and lacks:
        detail.append(f'only the base run said: {cut(lacks[0])}')
    if any(n in partial or not failed[n] or not old['failed'][n] for n in other):
        detail.append('to read such an error, repeat the command with its whole output, without a pipe; for pytest use --tb=short')
    if before:
        detail.append(f'failed before too ({len(before)}): {some(before, 3)}')
    if now['unnamed']:
        detail.append(f"{now['unnamed']} failure(s) without a name in the report")
    if new:
        return 'NEW FAIL', detail
    if unknown or other or now['unnamed']:
        return 'UNKNOWN', detail
    if status != old['status']:
        return 'UNKNOWN', [f"exit {status}, before {old['status']}", *detail]
    if now.get('go_text'):
        return 'UNKNOWN', ['Go not checked: use go test -json', *detail]
    if now['stopped'] or now['ran'] <= 0:
        reason = [now['why']] if now['why'] else []
        return 'NOT RUN', ['an old failure stops the run before the other tests', *reason, *detail]
    if set(links) - {'|'}:
        return 'UNKNOWN', ['an old failure may hide another part of this command: give one plain command per check', *detail]
    return 'OLD FAIL', detail


def plain(text):
    """Leave out what differs in every run: addresses, times and temporary paths."""
    if text.startswith('E  '):
        text = re.sub(r"""(<\w*Mock\b[^<>\n]* id=)['"]\d+['"]>""", r'\1<id>>', text)
        text = re.sub(r'(?:<tmp>|/tmp|/private/tmp)/(?:pytest-of-[^/ \n]+/pytest-\d+|tmp[a-z0-9_]{8})/', '<tmp>/', text)
        text = re.sub(r'(?<=\.py:)\d+(?=:)|(?<=took )\d+(?:\.\d+)?(?=m?s\b)', '<variable>', text)
    return re.sub(r'(?<= at )0x[0-9a-fA-F]+(?=>)|(?m:^[ \t]*duration_ms: [\d.]+$)', '<variable>', text)


def operators(command):
    """Shell operators after cd and export."""
    lexer = shlex.shlex(command.strip(), posix=True, punctuation_chars='();<>|&\n')
    lexer.whitespace, lexer.commenters, first, links = ' \t\r', '', None, []
    try:
        for word in lexer:
            if not word or set(word) - set('();|&\n'):
                first = first or word
                continue
            link = word.strip('()\n') or (';' if '\n' in word else '')
            if link:
                if links or first not in ('cd', 'export', 'source', '.') or link not in ('&&', ';'):
                    links.append(link if link in ('&&', '||', '|') else ';')
                first = None
        words = shlex.split(command)
    except ValueError:
        return [';']
    for shell, flag, inner in zip(words, words[1:], words[2:]):
        if re.search(r'(^|/)(ba|z|da|k)?sh$', shell) and re.match(r'-\w*c$', flag):
            links += [';' if link == '|' else link for link in operators(inner)]
    return links


class Plan:
    """Match reports and build direct test commands."""

    def __init__(self, check, result=None):
        command, self.folder = check['command'].strip(), Path(check['folder'])
        self.head, self.keep, self.paths, self.runner, self.part = [], [], [], None, False
        while first := re.match(rf'cd\s+({WORD.pattern}?)\s*(&&|;)\s*', command):
            self.head.append(first[0].strip())
            self.folder = Path(os.path.realpath(self.folder / unquote(first[1])))
            command = command[first.end():]
        self.reported = {self.folder / name for name in (result or {}).get('reported', ())}
        failed = bool(result and result.get('failed'))
        if check.get('runner') and not (check['runner'] == 'go' and re.match(r'go\s+test\b', command)):
            self.part = failed  # a wrapper may stop early
            self.head = ['cd ' + shlex.quote(str(self.folder)) + ' &&']
            command = RUNNERS[check['runner']]
        if re.match(r'go\s+test(?:\s|$)', command) and not operators(command):
            self.runner = 'go'
            args, self.part = [], False
            for word in command.split()[2:]:
                if word == '.' or word.startswith('./'):
                    args.append(word)
                elif re.fullmatch(r'--?(?:test\.)?short(?:=true)?|--?count=[1-9]\d*', word):
                    self.keep.append(word)
                elif word not in ('-json', '-v'):
                    self.part = True
            if not check.get('runner'):
                self.paths = [self.folder / w for w in args or ['.']]
            return
        if re.search(r'(^|[\s;&(])(cd|pushd)\s', command):
            return  # the folder is not certain
        line = re.sub(r'\s*\d?>>?\s*(&\d|/dev/null)(?=\s|$)', '', command)
        words = WORD.findall(line)
        bare = [re.sub(r"""'[^']*'|"(\\.|[^"\\])*"|\\.""", '', w) for w in words]
        end = bare.index('|') if '|' in bare else len(words)
        words, bare = words[:end], bare[:end]
        known = RUNNER.search(' '.join(re.sub(r'\s', '_', w) for w in words))
        clear = known and not set(operators(command)) - {'|'} and not re.search(r'[`\n]|\$\(', command) and not any(
            re.search(r'[;|<>()#]|(?<!&)&(?!&)', w) for w in bare)
        if not clear:
            self.part = failed
            return
        count = len(known.string[:known.end()].split())
        self.keep = words[:count]
        clear = all(BEFORE.fullmatch(unquote(w)) or RUNNER.search(w) for w in self.keep[:-1])
        clear = clear and 'PYTEST_ADDOPTS' not in ' '.join([*self.keep, *(n for n, _ in check.get('env', ()))])
        self.part |= not clear
        name = known[1].split()[-1]
        if name in ('pytest', 'py.test'):
            self.keep.append('--continue-on-collection-errors')
        rest = [(w, unquote(w)) for w in words[count:]]
        while rest:
            word, text = rest.pop(0)
            if name == 'unittest' and text == 'discover':
                self.part |= any(value.startswith('-k') for _, value in rest)
                break  # direct runs take files instead of discovery options
            option, path, inner = text.split('=')[0], *self.find(text, name)
            if FAST.fullmatch(text):
                if text in ('--maxfail', '--bail') and rest and rest[0][1].isdigit():
                    rest.pop(0)
            elif option in FILTERS:  # it selects tests by name
                self.part = True
                value = text if '=' in text else rest.pop(0)[1] if rest and option not in ('--lf', '--last-failed') else ''
                # Keep deliberate exclusions.
                clear = clear and option not in ('-m', '--ignore', '--deselect') and not re.search(r'\bnot\b|\(\?', value)
            elif text in VALUED.get(name, ()) and rest:
                self.keep += [word, rest.pop(0)[0]]
            elif text == '--cov':  # may or may not have a value
                self.part, rest = True, rest[1:] if rest and not rest[0][1].startswith('-') and not TEST.search(rest[0][1]) else rest
            elif FLAGS.fullmatch(text) or text == 'run' and name == 'vitest':
                self.keep.append(word)
            elif path and not text.startswith('-'):
                self.paths.append(path)
                self.part |= bool(inner)
            elif not DROPPED.fullmatch(text):
                clear = False
                self.part = True
        self.runner = name if clear else None
        if result and not self.reported and self.single(result, self.paths):
            self.reported.update(self.paths)

    def single(self, result, paths):
        return self.runner in ('node', 'unittest') and len(paths) == 1 and result['ran'] > 0 and not result.get('stopped')

    def find(self, text, runner):
        name, _, rest = text.partition('::')
        parts = name.split('.') if runner == 'unittest' and not (self.folder / name).exists() else []
        for end in range(len(parts), 0, -1):
            path = self.folder.joinpath(*parts[:end - 1], parts[end - 1] + '.py')
            if path.is_file():
                return path, '.'.join(parts[end:])
        path = Path(os.path.normpath(self.folder / name))
        return (path if path.exists() else None), rest

    def covers(self, file):
        return not self.part and file in self.reported

    def runs(self, file, tests):
        """Avoid tests that may use real services."""
        python = self.runner in PYTHON
        if self.runner in (None, 'go') or self.folder not in file.parents or python != (file.suffix == '.py') or file.suffix == '.go':
            return False
        name = str(file.relative_to(self.folder))
        if name.startswith('-'):
            return False
        if any(p in file.parents and APART.search(os.path.relpath(p, self.folder)) for path in self.paths for p in (path, path.parent)):
            return True  # already requested
        # A path pattern may match another file.
        same = [] if python or self.runner in ('node', 'mocha', 'ava') else [t for t in tests if name in t and APART.search(t)]
        return not (APART.search(name) or same or MARKED.search(file.read_text('utf-8', 'replace')))

    def swap(self, files):
        flags = ['-v'] if self.runner == 'unittest' and len(files) > 1 else []
        return ' '.join([*self.head, *self.keep, *flags, *(shlex.quote(str(f.relative_to(self.folder))) for f in files)])


def unquote(word):
    try:
        return ''.join(shlex.split(word))
    except ValueError:
        return word


def key(path):
    """The name under which other files import this one."""
    return re.sub(r'(?<=[^/])/(__init__|index)$', '', CODE.sub('', path))


def endings(keys):
    return {k[i + 1:] for k in keys for i, letter in enumerate(k) if letter == '/'}


def uses(path, text, keys, ends):
    found, here = set(), os.path.dirname(path)
    for token in re.findall(r'(?<![\w@~./-])[\w@~-]*(?:[./]+[\w@~-]+)+', text):
        if '/' in token or CODE.search(token):
            found.add(key(os.path.normpath(os.path.join(here, token))) if token[0] == '.' else key(token).lstrip('@~/'))
        else:
            parts = token.split('.')[:12]
            found |= {'/'.join(parts[:n]) for n in range(2, len(parts) + 1)}
    for dots, name, items in re.findall(r'(?m)^[ \t]*(?:from[ \t]+(\.*)([\w.]*)[ \t]+)?import[ \t]+(\([^()]*\)|[^\n#;]+)', text):
        base = os.path.join(here, *['..'] * (len(dots) - 1)) if dots else ''
        items = re.findall(r'\w+', re.sub(r'\bas\s+\w+', '', items))
        found |= {os.path.normpath(os.path.join(base, name.replace('.', '/'), n)) for n in ['', *items]}
    return any(f in keys or '/' in f and f in ends for f in found)


def users(root, area, paths, names_used=()):
    keys = {key(p) for p in paths}
    # Without a package around it, a Python file is imported by its bare name.
    keys |= {Path(p).stem for p in paths if p.endswith('.py') and not (root / p).with_name('__init__.py').exists()}
    names = sorted({Path(k).name for k in keys} | {Path(p).stem for p in paths if '/index.' in p} | set(names_used))
    words = [w for name in names for w in ('-e', name)]
    # Git tries separate patterns one by one.
    lists = ['|'.join(map(re.escape, names[i:i + 500])) for i in range(0, len(names), 500)]
    patterns = [w for text in lists for w in ('-e', f'(?<![A-Za-z0-9_])(?:{text})(?![A-Za-z0-9_])')]
    listed = git(root, '--literal-pathspecs', 'grep', '-lzP', '--untracked', *patterns, '--', area)
    if listed is None:  # not every Git knows -P
        listed = git(root, '--literal-pathspecs', 'grep', '-lzwF', '--untracked', *words, '--', area)
    if listed is None:
        if git(root, 'grep', '-q', '--untracked', '-e', '', '--', '.') is None:
            raise OSError('git grep failed')
        return {}
    texts = {n: (root / n).read_text('utf-8', 'replace') for n in listed.split('\0') if CODE.search(n) and not n.endswith('.go') and not NOISE.search(n) and n not in paths
             and (root / n).is_file() and (root / n).stat().st_size < 1_000_000}
    ends = endings(keys)
    match = re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, names_used)) + r')(?!\w)') if names_used else None
    return {n: text for n, text in texts.items() if uses(n, text, keys, ends) or match and TEST.search(n) and match.search(text)}


def changed_names(root, commit, sources):
    """Declarations in the diff, enclosing Python definitions and data file names."""
    names = {Path(p).name for p in sources if not SOURCE.search(p)}
    diff = git(root, 'diff', '--no-renames', '-U0', commit, '--', *sources) or ''
    for block in diff.split('\ndiff --git '):
        names.update(re.findall(r'(?m)^(?:@@.*?@@ |[+-][ \t]*)(?:export )?(?:async )?(?:def|class|function|const|let|var)\s+(\w{3,})', block))
        path = re.search(r'(?m)^\+\+\+ b/(.+\.py)$', block)
        if not path or path[1] not in sources or (root / path[1]).is_symlink():
            continue
        lines = [int(n) for n in re.findall(r'(?m)^@@ .*? \+(\d+)', block)]
        with contextlib.suppress(SyntaxError, ValueError):
            for node in ast.walk(ast.parse((root / path[1]).read_bytes())):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and len(node.name) >= 3:
                    if any(node.lineno <= line <= node.end_lineno for line in lines):
                        names.add(node.name)
    return {n for n in names if not n.startswith('__')}


def removed_tests(root, commit, changed):
    """Names alone cannot tell whether a replacement covers the same behavior."""
    def tests(text):
        tree = ast.parse(text)
        for group in [tree, *(n for n in tree.body if isinstance(n, ast.ClassDef))]:
            for node in group.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test'):
                    yield '::'.join(filter(None, (getattr(group, 'name', ''), node.name)))

    for status, path in changed:
        if status in ('M', 'D') and path.endswith('.py') and TEST.search(path) and not (root / path).is_symlink():
            with contextlib.suppress(SyntaxError, ValueError):
                old = set(tests(git(root, 'show', commit + ':' + path) or ''))
                now = set(tests((root / path).read_bytes())) if status != 'D' else set()
                if old - now:
                    yield path, sorted(old - now), now - old


def support_file(file, result):
    """Pytest found nothing, and the source has no test functions either."""
    if result['status'] == 5 and result['seen'] and not any(
            result[k] for k in ('ran', 'failed', 'skipped', 'deselected', 'unnamed')):
        with contextlib.suppress(OSError, SyntaxError, ValueError):
            return not any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test')
                           for n in ast.walk(ast.parse(file.read_bytes())))
    return False


def same_skips(now, old):
    if not now.get('skips') or not old or old['status'] not in (0, 1) or old['stopped']:
        return False
    files = {name.split('::')[0] for name in now['skips']}
    return (now['skips'] == old.get('skips') and now['skip_reasons'] == old['skip_reasons']
            and now['skipped'] == old['skipped'] == len(now['skips']) == sum(n for n, _ in now['skip_reasons'])
            and files <= now['reported'] & old['reported'])


def affected(root, area, commit, changed):
    tests = [n for _, n in changed if TEST.search(n) and (root / n).is_file()]
    sources = [n for _, n in changed if not TEST.search(n) and not n.endswith(('.md', '.rst'))]
    if not sources:
        return tests
    names = changed_names(root, commit, sources)
    direct = users(root, area, sources, names)
    between = [n for n in direct if not TEST.search(n)]
    found = {**(users(root, area, between) if between else {}), **direct}

    def rank(name):
        near = max(len(set(Path(name).parts) & set(Path(s).parts)) for s in sources)
        hits = names.intersection(re.findall(r'\w+', found[name]))
        imports = len(re.findall(r'(?m)^[ \t]*(?:from|import)\s', found[name]))
        return name not in direct, -len(hits), -near, imports, name
    return tests + sorted((n for n in found if TEST.search(n) and n not in tests), key=rank)


def at_limit(count):
    return count >= MOST


def go_related(root, changed, checks, limit, base, limited=at_limit):
    """Follow imports in the module. For a deleted package, also read the old graph."""
    modules, more, left = {}, [], []
    for _, name in changed:
        if name.endswith('.go'):
            path = (root / name).parent
            folder = next(p for p in (path, *path.parents) if p == root or (p / 'go.mod').is_file())
            modules.setdefault(folder, set()).add(path)
    until = time.monotonic() + min(limit, RELATED)

    def go(cwd, *args):
        process = start_tracked(['go', *args], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            status, data = finish(process, max(0, until - time.monotonic()))
        except subprocess.TimeoutExpired:
            kill(process.pid)
            finish(process)
            raise OSError('go ' + args[0] + ' timed out')
        if status:
            raise OSError('go ' + args[0] + ' failed')
        return os.fsdecode(data)

    def graph(cwd):
        fields = '{{.ImportPath}}\t{{.Dir}}\t{{join .Imports " "}} {{join .TestImports " "}} {{join .XTestImports " "}}'
        paths = {}
        for line in go(cwd, 'list', '-e', '-f', fields, './...').splitlines():
            parts = line.split('\t')
            if len(parts) != 3 or not Path(parts[1]).is_relative_to(cwd):
                raise OSError('unexpected go list output')
            name, path, imports = parts
            paths[name] = folder / Path(path).relative_to(cwd)
            for dep in imports.split():
                callers.setdefault(dep, set()).add(name)
        return paths

    for folder, dirs in modules.items():
        plans = [(p, c) for c in checks if (p := Plan(c)).runner == 'go' and p.folder.is_relative_to(folder)]
        settings = dict(plans[0][1]['env'] if plans else (), GOPROXY='off', GOTOOLCHAIN='local')
        env = dict(os.environ, **settings)
        if not shutil.which('go', path=env.get('PATH')):
            raise OSError('go is not installed or not on PATH')
        if not plans or not (folder / 'go.mod').is_file():
            raise OSError('give go test or --runner go inside the changed module')
        plan, check = plans[0]
        if any(p.part or p.keep != plan.keep or c['env'] != check['env'] for p, c in plans):
            raise OSError('unsupported or conflicting go test options')
        flags = env.get('GOFLAGS') or go(folder, 'env', 'GOFLAGS')
        if any(not re.fullmatch(r'--?(p=\d+|mod=readonly|modcacherw|short|v|count=1)', w) for w in flags.split()):
            raise OSError('GOFLAGS may filter tests')
        callers = {}
        paths = graph(folder)
        seeds = paths
        if missing := dirs - set(paths.values()):
            if any(path.is_file() for path in (root / n for _, n in changed) if path.parent in missing and path.suffix == '.go'):
                raise OSError('go list missed a changed package')
            seeds = {**graph(base() / folder.relative_to(root)), **paths}
            if not dirs <= set(seeds.values()):
                raise OSError('go list missed a changed package')
        todo = [n for n in seeds if seeds[n] in dirs]
        seen = set(todo)
        for name in todo:
            extra = callers.get(name, set()) - seen
            todo.extend(sorted(extra))
            seen.update(extra)
        chosen = []
        for name in todo:
            if name not in paths or any(paths[name] == p or p.name == '...' and paths[name].is_relative_to(p.parent)
                                        for task, _ in plans for p in task.paths):
                continue
            path = str(paths[name].relative_to(root))
            if APART.search(path) or any(APART.search(f.name) for f in paths[name].glob('*_test.go')) or limited(len(chosen)):
                left.append(path)
            else:
                chosen.append(name)
        if chosen:
            packages = ['./' + str(paths[n].relative_to(folder)) for n in chosen]
            more.append(dict(name='related', folder=str(folder), env=list(settings.items()), packages=chosen,
                             files=[str(paths[n].relative_to(root)) for n in chosen],
                             command=shlex.join(['go', 'test', '-json', '-count=1', *plan.keep, *packages])))
    return more, left


def related(root, commit, changed, checks, limited=at_limit, results=None, discovered=None):
    """Return batches, omitted paths and projects without a known runner."""
    plans = [Plan(c, (results or {}).get(i)) for i, c in enumerate(checks)]
    groups, left, more = {}, [], []
    areas = {}  # several projects in one repository may have files of the same name
    for status, name in changed:
        if name.endswith('.go'):
            continue
        inside = [p.folder for p in plans if p.runner != 'go' and p.folder in (root / name).parents and root in p.folder.parents]
        areas.setdefault(max(inside, key=lambda f: len(f.parts), default=root), []).append((status, name))
    named = [f for p in plans if results and p.runner != 'go' for f in p.paths
             if root in f.parents and TEST.search(f.name) and f.is_file()]
    tests = [n for n in (git(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard') or '').split('\0') if TEST.search(n)]
    for p in plans:
        if p.part and p.reported:
            named.extend(root / n for n in tests if root / n in p.reported)
    with ThreadPoolExecutor(4) as pool:
        try:
            found = list(pool.map(lambda area: affected(root, str(area), commit, areas[area]), areas))
        except SystemExit:  # leaving the pool waits for its searches
            stop()
            raise
    todo, home, used = [[root / n for n in names] for names in found], {}, {}
    for area, names in zip(areas, todo):
        home.update(dict.fromkeys(names, area))
    todo = [f for row in zip_longest(*todo) for f in row if f]  # one per project first
    requested = set(named) | {root / n for _, n in changed}
    for file in dict.fromkeys(f for f in todo + named if not any(p.covers(f) for p in plans)):
        home.setdefault(file, root)
        fit = [n for n, p in enumerate(plans) if p.runs(file, tests)]
        if (discovered is not None and file not in requested and file.suffix == '.py'
                and not any(path in file.parents for p in plans for path in p.paths)
                and any(p.runner in ('pytest', 'py.test') and p.folder in file.parents for p in plans)):
            discovered.add(str(file.relative_to(root)))
        if fit and not limited(used.get(home[file], 0)):
            groups.setdefault(max(fit, key=lambda n: max(
                len(os.path.commonpath([file, p])) for p in plans[n].paths or [plans[n].folder])), []).append(file)
            used[home[file]] = used.get(home[file], 0) + 1
        else:
            left.append(str(file.relative_to(root)))
    def reached(file):
        return any(p.runner not in (None, 'go') and p.folder in file.parents and (p.runner in PYTHON) == (file.suffix == '.py') for p in plans)

    lost = []
    for name in left:
        file = root / name
        if not reached(file) and not APART.search(name) and not MARKED.search(file.read_text('utf-8', 'replace')):
            area = home[file]
            if area == root and any(p.folder != root for p in plans):  # name the part of the repository
                area = root / Path(name).parts[0] if len(Path(name).parts) > 1 else root
            lost.append(os.path.relpath(area, root))
    lost = list(dict.fromkeys(lost))
    parts = [[(n, files[i:i + 5]) for i in range(0, len(files), 5)] for n, files in groups.items()]
    for n, part in [p for row in zip_longest(*parts) for p in row if p]:  # alternate projects
        more.append(dict(checks[n], name='related', plan=plans[n], command=plans[n].swap(part), files=[str(f.relative_to(root)) for f in part]))
    return more, left, lost


def above(paths, cwd, root):
    """Suggest paths relative to the project root."""
    names = [p for p in dict.fromkeys(paths) if p and not os.path.isabs(p) and '..' not in Path(p).parts
             and not os.path.lexists(cwd / p) and os.path.exists(root / p)] if root in cwd.parents else []
    return [f'no {some([cut(n, 40) for n in names], 2)} in {cut(str(cwd.relative_to(root)), 60)}, where you are. '
            'If you mean the main folder, run this command there'] if names else []


def reason_against_base(command, root, cwd, env):
    """Say why a run on the base copy could test the present code or change real files."""
    if re.search(r'\b(npm|pnpm|yarn|bun|pip[\d.]*|uv|poetry|pipenv|bundle|composer)\s+(-\S+\s+([^-\s]\S*\s+)?)*'
                 r'(ci|i|install|add|sync|update|upgrade)(\s|$|[;&|)])', command):
        return 'the command installs packages'
    if re.search(r'~|`|\$\(|\$\{?(HOME|OLDPWD)\b', command):
        return 'the command finds its folder through the shell; give the path itself'
    try:
        words = shlex.split(moved(command, root, Path('/copy')))
    except ValueError:
        return 'the command has an open quote'
    def inside(path):
        for place in [path.resolve(), *path.resolve().parents]:
            try:
                if os.path.samefile(place, root):
                    return True
            except OSError:  # missing or not readable, so look at its parent
                pass
        return False

    folder = Path(os.path.normpath(cwd / words[1])) if words[:1] == ['cd'] and len(words) > 1 else cwd
    settings = [moved(v, root, Path('/copy')) for v in env.values()]
    for part in [part for word in [*words, *settings] for part in re.split(r'[=:]', word)]:
        for start in {cwd, folder}:
            path = Path(os.path.normpath(start / part))
            if (part.startswith('/') or '..' in part and root not in [path, *path.parents]) and inside(path):
                return f'{cut(part, 80)} leads to the present code'
    tools = [shutil.which(t, path=env.get('PATH')) for t in ('python3', 'python')] + [w for w in words if '/bin/' in w]
    prefixes = [Path(os.path.normpath(folder / t.split('/bin/')[0])) for t in tools if t and '/bin/' in t]
    prefixes += [Path(env['VIRTUAL_ENV'])] if env.get('VIRTUAL_ENV') else []
    if any(os.access(p, os.R_OK) and not inside(p) and points_back(p, root) for p in prefixes):
        return 'an editable install leads to the present code'


def base_files(root, commit, target, scratch):
    target.mkdir()
    parallel = f'-c checkout.workers={min(os.cpu_count() or 1, 8)}'.split()  # halves the time for many files
    for args in (['read-tree', commit], ['checkout-index', '-a', '-f', f'--prefix={target}/']):
        # Git starts helpers here, so they share a process group.
        if finish(start_tracked(['git', '--no-optional-locks', '-C', str(root), *parallel, *args], env=dict(os.environ, GIT_INDEX_FILE=str(scratch / 'index')),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))[0]:
            raise OSError(f'git {args[0]} failed')


def remove(folder):
    subprocess.run(['rm', '-rf', '--', str(folder)], stderr=subprocess.DEVNULL)


def base_copy(root, commit, target, scratch):
    index = str(scratch / 'index')
    # Some tests read the Git state. The copy gets a repository of its own that only borrows the objects.
    env = {k: v for k, v in os.environ.items() if k not in PLACE}
    store = os.path.realpath(os.path.join(root, (git(root, 'rev-parse', '--git-common-dir') or '').strip()))
    kind = (git(root, 'rev-parse', '--show-object-format') or 'sha1').strip()
    if not subprocess.run(['git', '-c', 'init.defaultRefFormat=files', 'init', '-q', '--template=', f'--object-format={kind}', str(target)], env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        own, branch = target / '.git', (git(root, 'symbolic-ref', '-q', 'HEAD') or '').strip()
        (own / 'objects/info/alternates').write_text(os.path.join(store, 'objects') + '\n')
        (own / 'packed-refs').write_bytes(os.fsencode(git(root, 'for-each-ref', '--format=%(objectname) %(refname)') or ''))
        (own / 'HEAD').write_text((f'ref: {branch}' if branch else commit) + '\n')
        if branch:
            (own / branch).parent.mkdir(parents=True, exist_ok=True)
            (own / branch).write_text(commit + '\n')
        for remote in (git(root, 'remote') or '').splitlines():
            url = (git(root, 'config', f'remote.{remote}.url') or '').strip()
            git(target, 'config', f'remote.{remote}.url', url)
            git(target, 'config', f'remote.{remote}.pushurl', 'no-push-from-the-copy')
        if os.path.isfile(os.path.join(store, 'shallow')):
            shutil.copy(os.path.join(store, 'shallow'), own)
        shutil.copy(index, own / 'index')
    notes = ['submodules are not in the base copy'] if (root / '.gitmodules').is_file() else []
    # Tests may need local settings that Git ignores.
    for name in git(root, 'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--directory').split('\0'):
        source = root / name
        if re.search(r'(^|/)(\.env[^/]*|[^/]*\.(cfg|ini|conf|toml|properties|json|ya?ml))$', name) and source.is_file() \
                and not source.is_symlink() and source.stat().st_size < 1_000_000 and (target / name).parent.is_dir():
            shutil.copy(source, target / name)
    # Ignored dependency folders are copied, so that no command can change the real ones. APFS and Btrfs share the data.
    for name in git(root, 'ls-files', '-z', '--others', '--directory').split('\0'):
        source, link = root / name, target / name.rstrip('/')
        if name.endswith('/') and source.name in DEPENDENCIES and link.parent.is_dir() and not link.exists():
            if points_back(source, root):
                notes.append(f'{name} is not in the base copy: it points to the present code')
            else:
                how = ['-cR'] if sys.platform == 'darwin' else ['-R', '--reflink=auto']
                if subprocess.run(['cp', *how, str(source), str(link)], stderr=subprocess.DEVNULL).returncode:
                    shutil.rmtree(link, ignore_errors=True)
                    notes.append(f'{name} could not be copied for the base run')
    return notes


def points_back(folder, root):
    """True if a workspace link or an editable install leads from here into the project."""
    for entry in [*folder.glob('*'), *folder.glob('@*/*')]:
        real = entry.resolve()
        if entry.is_symlink() and root in real.parents and not set(real.parts) & set(DEPENDENCIES):
            return True
    for pattern in ('lib/python*/site-packages/*.pth', 'lib/python*/site-packages/__editable__*'):
        for path in folder.glob(pattern):
            text = path.read_text('utf-8', 'replace').replace(str(folder), '')
            if re.search(re.escape(str(root)) + r'(?![\w.-])', text):
                return True
    return False


def moved(text, root, copy):
    for path in (str(root), str(root)[len('/private'):] if str(root).startswith('/private/') else str(root)):
        text = re.sub(r'(?<![\w.-])' + re.escape(path) + r'(?![\w.-])', lambda _: str(copy), text)
    return text


def shared_folder(key, parent=None):
    folder = Path(parent or tempfile.gettempdir()) / f'fw-tasks-{os.getuid()}-{hashlib.sha256(key.encode()).hexdigest()[:16]}'
    if not parent:
        folder.mkdir(mode=0o700, exist_ok=True)
    elif not folder.exists():
        return folder
    info = folder.lstat()  # the commands in it will run, so nobody else may write here
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise SystemExit(f'{folder} is not a private folder of yours')
    return folder


def session(event=None):
    """Use a short hash. Never put a host ID into a path or a reminder."""
    keys = ('CLAUDE_CODE_SESSION_ID', 'CODEX_SESSION_ID', 'CODEX_THREAD_ID', 'OPENCODE_SESSION_ID', 'PI_SESSION_ID')
    value = os.getenv('FORKWING_SESSION_ID') or (event.get('session_id') if event is not None else
                                               next((os.environ[k] for k in keys if os.getenv(k)), None))
    return hashlib.sha256(value.encode()).hexdigest()[:16] if isinstance(value, str) and value else ''


def round_folder(root, scope, write=False):
    """Workers and hooks may have different temporary folders."""
    folder = root / git(root, 'rev-parse', '--git-dir').strip() / 'forkwing' / scope
    try:
        if write:  # a plain check leaves nothing behind
            folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=next(p for p in (folder, *folder.parents) if p.is_dir())):
            return folder, True
    except OSError:  # a sandbox without access to it
        return shared_folder(f'round {root} {scope}'), False


def task_lists(root, scope, folder):
    """Git access can return between two tasks."""
    return {folder, *(shared_folder(f'round {root} {scope}', p)
                      for p in (tempfile.gettempdir(), f'/tmp/claude-{os.getuid()}'))}


def inventory(root, names):
    """Read each host's paths relative to its install folder, including ignored installs."""
    own = Path(__file__).resolve().parents[1]
    places = {root}
    if own.is_relative_to(root) and own.parent.name == 'skills' and own.parents[2].is_relative_to(root):
        places.add(own.parents[2])
    places.update((root / n).parents[3] for n in names if n.endswith('/skills/forkwing/installed.json'))
    for place in places:
        for host in ('.agents', '.claude', '.opencode'):
            folder = place / host / 'skills/forkwing'
            path = folder / 'installed.json'
            if not path.is_file() or path.resolve() != path:
                continue
            record = stored(path, {})
            checksum = record.pop('checksum', None)
            data = json.dumps(record, separators=(',', ':'), ensure_ascii=False).encode()
            if hashlib.sha256(data).hexdigest() != checksum:
                continue
            yield str(path.relative_to(root)), hashlib.sha256(path.read_bytes()).hexdigest()
            for name, digest in record['files'].items():
                file = place / name
                if '..' not in Path(name).parts and (file.is_relative_to(folder) or name in (
                        'AGENTS.md', '.codex/hooks.json', '.pi/extensions/forkwing.js', '.opencode/plugins/forkwing.js')):
                    yield str(file.relative_to(root)), digest


def snapshot(root, base, installed=None):
    """One view of Git and the installed files for --allow, related tests and the gate."""
    fields = git(root, 'diff', '--no-renames', '--name-status', '-z', base, '--').split('\0') if base else []
    changed = dict(zip(fields[1::2], fields[::2]))
    names = git(root, 'ls-files', '-z', '--others', '--exclude-standard', *([] if base else ['--cached']))
    own = Path(__file__).resolve().parents[1]
    manual = not (own / 'installed.json').exists()
    changed.update((n, 'new') for n in names.split('\0') if n and not NOISE.search(n)
                   and not (manual and (root / n).is_relative_to(own)))
    if installed is None:
        installed = dict(inventory(root, changed))
    code = {}
    for name in changed.keys() | installed.keys():
        if name not in installed and re.search(r'\.(md|log)$|(?<!requirements)\.txt$|(^|/)\.look/', name):
            continue
        path, digest = root / name, ''
        with contextlib.suppress(OSError, RuntimeError):
            if path.is_file() and path.resolve() == path:
                info = path.stat()
                digest = f'{info.st_size} {info.st_mtime_ns}'
                if info.st_size < 5e6:
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if name in installed:
            if digest == installed[name]:
                changed.pop(name, None)
                continue
            changed[name] = 'M' if path.exists() else 'D'
        code[name] = digest
    return changed, code, installed


def stored(file, default):
    try:
        found = json.loads(file.read_text())
        return found if isinstance(found, type(default)) else default
    except (OSError, ValueError):
        return default


def store(file, value):
    part = file.with_name(f'{file.name}.{os.getpid()}')
    part.write_text(json.dumps(value))
    part.replace(file)


def gate():
    """Exit 2 to remind the lead once."""
    try:
        said = json.loads(sys.stdin.read() or '{}')
        folder = Path(said.get('cwd') or '.').resolve()
        if said.get('stop_hook_active') or not shutil.which('git') or not (found := git(folder, 'rev-parse', '--show-toplevel')):
            return 0
        root = Path(found.strip()).resolve()
        scope = session(said)
        if not scope or os.getenv('FORKWING_GATE_ROOT', str(root)) != str(root):
            return 0
        kept, _ = round_folder(root, scope)
        ready = sorted(p for d in task_lists(root, scope, kept) for p in d.glob('*.open')
                       if time.time() - p.stat().st_mtime < 12 * 3600)
        last = stored(kept / 'last.json', {})
        path = Path(__file__).resolve()
        script = "the skill's check.py"
        if path.is_relative_to(root):
            script = 'python3 ' + shlex.quote(os.path.relpath(path, folder))
        fresh = last and time.time() - last['time'] < 12 * 3600
        why = []
        if ready:
            base = stored(ready[0], '').partition(':')[0]
            moved_on = base and base != (git(root, 'rev-parse', '--verify', '-q', 'HEAD^{commit}') or '').strip()
            command = f'{script} --base {base[:12]} with their test commands' if moved_on else f'{script} --all'
            why.append(f'{some([p.stem for p in ready])}: tested alone, but nobody tested all changes together. When all agents are done run: {command}.')
        if fresh and last['bad']:
            again = f". Not passed since then: {some(last['failed'])}" if last['failed'] else ''
            why.append(f"The last complete check did not pass ({last['bad']}){again}. Repair it and check again, or tell the user plainly what fails.")
        if fresh and not ready and 'code' in last and snapshot(root, last['base'])[1] != last['code']:
            why.append(f'Code changed after the last complete check. Check it again with the test commands: {script}')
        if not why:
            return 0
        for file in ready:  # remind once, but keep the task until the joint check
            file.replace(file.with_suffix('.sent'))
        (kept / 'last.json').unlink(missing_ok=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return 0  # a broken gate must not lock anybody in
    print('Forkwing: not finished yet. ' + ' '.join(why), file=sys.stderr)
    return 2


def finished(kept, commit, code, verdicts, checks, problem, outside, allow, everything):
    """Remember a complete check for the gate. A smaller check cannot hide what it did not repeat."""
    commands = {c['command'] for c in checks}
    failed = [c['command'] for c, v in zip(checks, verdicts) if v not in ('OK', 'OLD FAIL')]
    before = stored(kept / 'last.json', {})
    if before and not everything:
        still = [c for c in before['failed'] if c not in commands]
        # Only a related old test failed, and after a commit nothing runs it again.
        related = before['bad'] and not before['failed'] and not before['outside'] and before['base'] != commit
        if (still or related or before['outside'] and not allow) and before['bad'] not in problem:
            problem = ', '.join(filter(None, [before['bad'], problem]))
        failed, outside = failed + still, outside or before['outside'] and not allow
        if not commands >= set(before['commands']):  # its related tests cover this kind of code, but no other files
            code = {**{n: s for n, s in code.items() if CODE.search(n)}, **{n: s for n, s in before['code'].items() if not CODE.search(n)}}
            commands |= set(before['commands'])
    store(kept / 'last.json', dict(time=time.time(), base=commit, bad=problem, failed=failed, outside=bool(outside), commands=sorted(commands), code=code))


def results(file):
    return {k: v for k, v in stored(file, {}).items() if isinstance(v, list) and len(v) == 2 and all(isinstance(n, int) for n in v)}


def learn(file, model, passed):
    kept = results(file)
    done, tried = kept.get(model, (0, 0))
    store(file, {**kept, model: [done + sum(passed), tried + len(passed)]})


def main():
    if sys.argv[1:] == ['--gate']:
        return gate()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add = parser.add_argument
    add('--base', default='HEAD', help='commit to compare with (default HEAD)')
    add('--allow', action='append', default=[], metavar='PATH', help='allow changes here (repeat, * matches)')
    add('--task', metavar='NAME', help='check the present code and save this command for --all')
    add('--session', metavar='ID', help='with --task, use the code from the lead')
    add('--all', action='store_true', help='repeat the saved commands for all tasks')
    add('--model', metavar='NAME', help='with --all, count first checks for this model')
    add('--missed', action='append', default=[], metavar='TASK', help='with --model, count a task that failed review')
    add('--runner', choices=RUNNERS, help='run related tests with this runner')
    add('--alone', action='store_true', help='skip the search for related tests')
    add('--env', action='append', default=[], nargs=2, metavar=('NAME', 'VALUE'), help='set a variable for every run')
    add('--serial', action='store_true', help='run one command at a time')
    add('--related-seconds', type=float, default=RELATED, help='time for related tests per version (default 60 seconds)')
    add('--full-related', action='store_true', help='lift the file and total time limits for related tests')
    add('--timeout', type=float, default=600, help='seconds per command (default 600)')
    add('commands', nargs='*', metavar='COMMAND', help='one quoted shell command per check')
    args = parser.parse_args()
    capped = False

    def limited(count):
        nonlocal capped
        if not args.full_related and at_limit(count):
            capped = True
            return True

    if args.full_related:
        args.related_seconds = float('inf')
    if os.name != 'posix':
        parser.error('check.py needs Linux or macOS. On Windows run it inside WSL.')
    if args.all == bool(args.commands) or args.task and (args.all or not re.fullmatch(r'[\w.-]{1,40}', args.task)):
        parser.error('give either commands or --all; a task name has letters, digits, "-", "_" and "."')
    if args.all and (args.alone or args.env):
        parser.error('--all runs related tests and uses the saved --env')
    if (args.model or args.missed) and not (args.model and args.all):
        parser.error('--model goes with --all, and --missed with --model')
    if args.runner and (args.all or args.alone):
        parser.error('give --runner with the test command or --task')
    cwd = Path.cwd().resolve()
    found = git(cwd, 'rev-parse', '--show-toplevel') if shutil.which('git') else None
    root = Path(found.strip()).resolve() if found else cwd
    commit = found and (git(root, 'rev-parse', '--verify', '-q', args.base + '^{commit}') or '').strip()
    if args.session is not None and (not args.task or not re.fullmatch('[a-f0-9]{16}', args.session)):
        parser.error('--session needs --task and the 16 character code from the lead')
    scope = args.session or session()
    rounds, shared = round_folder(root, scope, bool(args.task or args.all)) if found else (None, False)
    if found and not commit and (args.base != 'HEAD' or git(root, 'rev-parse', '--verify', '-q', 'HEAD')):
        parser.error(f'unknown base commit: {args.base}')
    checks = [dict(name=str(n), command=c, folder=str(cwd), env=args.env, runner=args.runner) for n, c in enumerate(args.commands, 1)]
    starts = [re.match(rf'\s*cd\s+({WORD.pattern}?)\s*(&&|;)', c) for c in args.commands]
    hints = above([*(unquote(s[1]) or '' for s in starts if s), *args.allow], cwd, root)
    whole = found and not (args.task or args.alone)

    folders = task_lists(root, scope, rounds) if found else set()

    def pending():
        if not whole:
            return {}
        return {p: tag for d in folders for suffix in ('*.open', '*.sent') for p in d.glob(suffix)
                if (tag := stored(p, '')).partition(':')[0] == commit}

    ready, files, covered, repeat = pending(), {}, set(), False
    if args.task or args.all or ready:
        kept = shared_folder(f'{root} {commit} {scope}')
        saved = kept / 'repeat'
        if args.task:
            saved.unlink(missing_ok=True)
            file = kept / f'{args.task}.json'
            tag = f'{commit}:{args.task}:{time.time_ns()}'
            if rounds:
                store(rounds / f'{args.task}.open', tag)
                for d in folders:
                    for suffix in (['sent'] if d == rounds else ['open', 'sent']):
                        path = d / f'{args.task}.{suffix}'
                        other = stored(path, '')
                        if other != tag and other.startswith(commit + ':'):
                            path.unlink(missing_ok=True)
            previous = [] if any(Plan(c).runner for c in checks) else [c for c in stored(file, []) if c.get('passed') and Plan(c).runner]
            checks = [dict(c, name=args.task, tag=tag) for c in checks]
            store(file, checks)
        else:
            signature = itemgetter('command', 'folder', 'env', 'runner')
            supplied = list(map(signature, checks))
            for path in sorted(kept.glob('*.json')):
                batch = stored(path, [])
                if not batch or any(not isinstance(c, dict) or not isinstance(c.get('passed'), bool)
                                    or not {'command', 'folder', 'env', 'runner', 'name'} <= c.keys() for c in batch):
                    continue
                tag = batch[-1].get('tag')
                if found and tag not in ready.values():
                    continue
                stamp = path.stat().st_mtime_ns
                if args.all:
                    checks.extend(dict(c, age=(time.time() - stamp / 1e9) // 60) for c in batch)
                if args.all or all(signature(c) in supplied for c in batch):
                    covered.add(tag)
                    files[path] = stamp
    if args.all:
        if not ready and not checks and saved.is_file():
            repeat = True
            age = (time.time() - saved.stat().st_mtime) // 60
            checks = [dict(c, age=age + c['age']) for c in stored(saved, [])]
        tasks = {c['name'] for c in checks} | {p.stem for p in ready}
        if unknown := set(args.missed) - tasks:
            parser.error(f"--missed knows no task {', '.join(sorted(unknown))}, only {', '.join(sorted(tasks))}")
        if not checks and not ready:
            parser.error('no --task since the last commit; give the commands instead')
    if whole and args.model:
        memory = root / git(root, 'rev-parse', '--git-common-dir').strip() / 'forkwing-models.json'
    changed, code, installed = snapshot(root, commit) if found and not args.task else ({}, {}, {})
    tracked = set(git(root, 'ls-tree', '-r', '--name-only', '-z', commit).split('\0')) if commit and not args.task else set()
    added = changed.keys() - tracked
    changes = [(s, n) for n, s in changed.items()]

    def new_path(path, check):
        command, folder = check['command'], os.path.relpath(check['folder'], root)
        inside = '' if folder == '.' else folder + '/'
        words = [w.strip('\'"./') for w in command.replace(f'{root}/', '').split()]
        return bool(commit and path) and any(
            (n == path or n.endswith('/' + path)) and (n[:-len(path)] in ('', inside) or n[:-len(path) - 1] in words)
            for n in added)

    def without_new(check):
        """Leave new test files out of the base run, if older test paths remain."""
        command = check['command']
        paths = {w: w.strip('\'"').split('::')[0] for w in command.split() if re.search(r'test.*(/|\.[a-z]+\b)', w)}
        gone = [w for w, path in paths.items() if new_path(path, check)]
        if any(f'/{path.rstrip("/")}/' in f'/{n}/' for w, path in paths.items() if w not in gone for n in tracked):
            for word in gone:
                command = re.sub(r'(?<!\S)' + re.escape(word) + r'(?!\S)', '', command)
        return command

    for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, interrupt)
    temp = Path(tempfile.mkdtemp(prefix='fw-check-')).resolve()
    logs, copy, notes = temp / 'logs', temp / 'base', []
    logs.mkdir()
    pool, copier = ThreadPoolExecutor(1 if args.serial else 4), ThreadPoolExecutor(1)

    moved_home, until = set(), 0

    def start(number, side):
        check = checks[number - 1]
        command, home = check['command'], Path(check['folder'])
        # Names of the same length, because a runner may cut off a long message in the middle of the path.
        scratch = temp / f"{'old' if side == 'base' else side}{number}"
        scratch.mkdir()
        env = dict(os.environ, TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch), PYTHONDONTWRITEBYTECODE='1')
        env['PYTEST_ADDOPTS'] = env.get('PYTEST_ADDOPTS', '') + ' -rfEs -vv'
        env.update(check['env'])
        env.pop('OLDPWD', None)
        folder, top = home, root
        if side == 'base':
            folder, top = copy / home.relative_to(root), copy
            env = {k: v if k in ('TMPDIR', 'TMP', 'TEMP') else moved(v, root, copy) for k, v in env.items() if k not in PLACE}
            command = moved(without_new(check), root, copy)
            if not folder.is_dir():
                return None
        elif not folder.is_dir() or check.get('age', 0) > 720:
            command, folder = 'echo "left too long ago, or its folder is gone"; exit 127', root
        env['PWD'] = str(folder)
        log = logs / f'{number}-{side}.log'
        limit = args.timeout
        if side == 'base' and now[number - 1]['status'] is None:
            limit = now[number - 1]['limit']
        while True:
            if 'files' in check:
                limit = min(limit, until - time.monotonic())
                if limit <= 0:
                    return None
            if number in moved_home:
                env['HOME'] = str(scratch)
            result = run(command, folder, env, log, limit, top, check.get('packages'))
            if check.get('runner') == 'go' and 'packages' not in result:
                result['go_text'] = True
            if side == 'base' or number in moved_home or not result or result['status'] in (0, None) or not result['denied']:
                return result
            moved_home.add(number)  # retry once with a writable home

    def run_all(side, numbers):
        jobs = {i: pool.submit(start, i + 1, side) for i in numbers}
        return {i: job.result() for i, job in jobs.items()}

    try:
        given = len(checks)
        discovered, aside, removed = set(), set(), []
        now, old, no_base, left, lost, failed_search = run_all('now', range(given)), {}, {}, [], [], None
        clean = {k: v for k, v in os.environ.items() if k not in ('PWD', 'OLDPWD', 'HOME')}

        def needs_base(i):
            """Compare uncertain failures and named pytest skips."""
            result = now[i]
            if whole and result['status'] == 0 and result.get('skips'):
                return True
            return (not result.get('invalid') and (result['status'] or result['failed'])
                    and judge(result, None, lambda name: False)[0] == 'UNKNOWN')

        def blocked(i):
            return commit and reason_against_base(checks[i]['command'], root, Path(checks[i]['folder']), dict(clean, **dict(checks[i]['env'])))

        files_ready = None
        def base():
            nonlocal files_ready
            if not files_ready:
                files_ready = copier.submit(base_files, root, commit, copy, temp)
            files_ready.result()
            return copy

        # A copy inside the project would show up in the search, so it has to wait there.
        if commit and not args.task and root not in temp.parents and any(needs_base(i) and not blocked(i) for i in range(given)):
            files_ready = copier.submit(base_files, root, commit, copy, temp)  # while the search goes on
        if commit and whole:
            try:
                more, left, lost = related(root, commit, changes, checks, limited, now, discovered)
                aside.update(f for f in left if f in discovered and '/integration/targets/' in '/' + f)
                left = [f for f in left if f not in aside]
                removed = list(removed_tests(root, commit, changes))
            except OSError as error:
                more, failed_search = [], f'related tests were not searched: {cut(str(error))}'
            try:
                go, skipped = go_related(root, changes, checks, args.timeout, base, limited)
                more += go
                left += skipped
            except OSError as error:
                failed_search = ', '.join(filter(None, [failed_search, f'Go not checked: {error}']))
            checks += more
            until = time.monotonic() + args.related_seconds
            now.update(run_all('now', range(given, len(checks))))
            for i, c in enumerate(checks):
                r = now[i]
                if 'plan' not in c or not r or r['status'] is None:
                    continue
                plan, batch = c['plan'], c['files']
                seen = {plan.folder / f for f in r.get('reported', ())}
                imports = {plan.folder / f for f in r['broken']
                           if re.search(r'^E +(?:ModuleNotFoundError|ImportError):', r['failed'][f], re.M)}
                if not seen and plan.single(r, batch):
                    continue
                c['files'] = []
                for f in batch:
                    if root / f in seen or (f in discovered and root / f in imports):
                        c['files'].append(f)
                        continue
                    if len(batch) > 1:
                        checks.append(dict(c, command=plan.swap([root / f]), files=[f]))
                        now[len(checks) - 1] = start(len(checks), 'now')
                    elif f in discovered and support_file(root / f, r):
                        aside.add(f)
                    else:
                        left.append(f)
                        if r.get('seen'):
                            hints.append(f"{f}: {r.get('deselected', 0)} test(s) left out by the project's settings")
                c['imports'] = [f for f in c['files'] if f in discovered and root / f in imports]
        failing = [i for i, r in now.items() if r and needs_base(i)] if not args.task else []
        failing += [i for i in range(given, len(checks)) if now[i] and now[i]['status'] is None and now[i]['limit'] > .8 * min(args.related_seconds, args.timeout)]
        for i in failing:
            no_base[i] = blocked(i)
        failing = [i for i in failing if not no_base[i]]
        if commit and failing:
            try:
                notes = base_copy(root, commit, base(), temp)
            except OSError as error:  # no base runs, so nothing is called old or new
                notes = [f'no base copy: {error}']
                shutil.rmtree(copy, ignore_errors=True)
            until = time.monotonic() + args.related_seconds
            old = run_all('base', failing)
        if found and not args.task:  # what the tests themselves wrote is no later change
            after, current, _ = snapshot(root, commit, installed)
            changed.update((n, after[n]) for n in installed.keys() & after.keys())
            indexed = set(git(root, 'ls-files', '-z').split('\0'))
            edited = {n for n in current if SOURCE.search(n) and (n in code or n in indexed)}
            code = {**{n: v for n, v in current.items() if n not in edited}, **{n: v for n, v in code.items() if SOURCE.search(n)}}
    finally:
        for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(number, finish_first)
        stop()
        pool.shutdown()
        copier.shutdown()
        if copy.is_symlink() or copy.is_dir():
            remove(copy)
        for entry in temp.iterdir():
            if entry.name != 'logs':
                shutil.rmtree(entry, ignore_errors=True) if entry.is_dir() else entry.unlink()
        for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(number, interrupt)
        if STOPPED:
            raise SystemExit(128 + STOPPED[0][0])

    against = ('present code only' if args.task else f'base {commit[:7]}' if commit else
               'no base: ' + ('no commit yet' if found else 'no Git repository'))
    alone = ', no search for related tests' if args.alone else ''
    lines = []
    passed, unchecked, renamed, old_skips = set(), set(), set(), []
    verdicts, ran, again, slow = [], 0, [], []
    for number, check in enumerate(checks, 1):
        before, after = old.get(number - 1), now[number - 1]
        if after is None:
            slow.extend(check['files'])
            if 'packages' in check:
                failed_search = failed_search or 'Go not checked: time limit'
            continue
        verdict, detail = judge(after, before, lambda name: new_path(re.split(r'::| > ', name)[0], check),
                                operators(check['command']), no_base.get(number - 1))
        if verdict in ('OK', 'OLD FAIL') and same_skips(after, before):
            old_skips.extend(after['skips'])
        if whole and verdict in ('OK', 'OLD FAIL') and (removed or before):
            folder = (check.get('plan') or Plan(check)).folder
            names = after.get('passed_tests', set())
            passed.update((folder / f, name) for f, name in names)
            for f, name in (before or {}).get('passed_tests', set()) - names:
                path = os.path.relpath(folder / f, root)
                if path not in changed:
                    unchecked.add(path + '::' + name)
        if verdict == 'NOT RUN' and Plan(check).runner == 'go':
            detail.insert(0, 'Go not checked')
        if 'files' in check:
            if (check.get('imports') and verdict in ('OLD FAIL', 'NOT RUN') and after['status'] == 1
                    and not after['stopped'] and before and not before['stopped']):
                # Another suite can need its own import path on both versions.
                aside.update(check['imports'])
                check['files'] = [f for f in check['files'] if f not in aside]
            if after['status'] is None and before and before['status'] is not None:
                verdict, detail = 'UNKNOWN', [f"did not finish in {after['limit']:.0f} seconds, but the old code did"]
            if verdict == 'NOT RUN' or (verdict == 'UNKNOWN' and before and before['status'] == after['status']
                                       and not after['failed'] and not after.get('invalid')):
                (slow if after['status'] is None else left).extend(check['files'])  # the runner itself stops here, with the old code too
                if 'packages' in check:
                    failed_search = failed_search or 'Go not checked: ' + detail[-1]
                continue
            if number - 1 in old and (not before or before['status'] is None):
                slow.extend(check['files'])
            else:
                ran += len(check['files'])
            if verdict == 'OLD FAIL':
                again.extend(after['failed'])
            if verdict in ('OK', 'OLD FAIL'):
                continue
        if args.task and verdict in ('NEW FAIL', 'UNKNOWN') and not after.get('go_text'):
            text = (logs / f'{number}-now.log').read_text('utf-8', 'replace').splitlines()
            verdict, detail = 'FAIL', text[-40:]
        verdicts.append(verdict)
        age = f" ({check['age']:.0f} min ago)" if 'age' in check else ''
        lines.append(f'{verdict:<8} [{check["name"]}]{age} {cut(" ".join(check["command"].split()), 160)}')
        lines.extend('    ' + (line if line.startswith(('  now:', '  before:')) else cut(line, 200)) for line in detail)
    outside = []
    if found and not args.task:
        lines.append(f'Changed ({len(changed)}): {some([f"{s} {n}" for n, s in changed.items()]) or "nothing"}')
        allowed = [os.path.relpath(a, root) for a in args.allow]
        outside = [n for n in changed if allowed and not any(
            a == '.' or n == a or n.startswith(a + '/') or fnmatch(n, a) for a in allowed)]
        if outside:
            lines.append(f'Outside --allow ({len(outside)}): {some(outside)}')
    elif args.allow:
        outside = ['unchecked']
        lines.append('Outside --allow: cannot be checked without Git')
    missing = [p.stem for p, tag in pending().items() if tag not in covered]
    if missing:
        lines.append(f'Missing task commands: {some(missing)}. Repeat --task in this temporary folder, then --all.')
    if whole and args.all and not shared:
        lines.append('No shared task list in Git. Give the test commands together instead of --all.')
        missing.append('task list')
    bad = Counter(v for v in verdicts if v not in ('OK', 'OLD FAIL'))
    for path, gone, added_names in removed:
        replaced = added_names and all((root / path, name) in passed for name in added_names)
        (renamed if replaced else unchecked).update(path + '::' + name for name in gone)
    if unchecked:
        failed_search = ', '.join(filter(None, [failed_search, 'old test names not checked: ' + ', '.join(sorted(unchecked))]))
    if failed_search or missing:
        bad['NOT RUN'] += len(missing) + bool(failed_search)
    skipped = sum(r.get('skipped', 0) for r in now.values() if r) - len(old_skips)
    incomplete = skipped + len(left) + len(slow) + bad['UNKNOWN'] + bad['NOT RUN']
    if outside or bad['NEW FAIL'] or bad['FAIL']:
        label, status = 'PROBLEMS', 1
    elif incomplete:
        label, status = 'INCOMPLETE', 1 if bad else 3
    else:
        label, status = 'CLEAN' if whole and commit else 'OK', 0
    print(f'{label}  {given} command(s), {against}{alone}; logs: {logs}')
    if scope and not (args.task or args.all or args.alone):
        print(f'Give workers --session {scope} with --task.')
    print(*lines, sep='\n')
    if renamed:
        print('removed or renamed tests, look at them: ' + ', '.join(sorted(renamed)))
    if aside:
        print('Related, outside this runner: ' + ', '.join(sorted(aside)))
    if old_skips:
        print(f'{len(old_skips)} skipped on both versions: ' + ', '.join(old_skips))
    if ran:
        units = 'file(s) or package(s)' if any('packages' in c for c in checks) else 'file(s)'
        print(f'Related: ran {ran} more test {units} that use the changed code' + ', nothing new fails' * (not status)
              + (f'. Failed before too: {some(again, 3)}' if again else ''))
    if slow:
        print(f'Related, not finished in time ({len(slow)}): {some(slow, 12)}')
    if left:
        print(f'Related, not run ({len(left)}): {some(left, 4)}')
    if slow or left:
        (logs / 'skipped.txt').write_text(''.join(f'{path}\n' for path in [*slow, *left]))
        print('All skipped paths are in skipped.txt in the log folder.')
        if not args.full_related and (slow or capped):
            retry = shlex.join([sys.executable, sys.argv[0], '--full-related', *sys.argv[1:]])
            if args.env:
                script = logs / 'retry.sh'
                script.write_text(retry + '\n')
                retry = shlex.join(['sh', str(script)])
            print('To run all eligible related tests:', retry, sep='\n')
    if moved_home:
        moved_names = ', '.join(dict.fromkeys(checks[n - 1]['name'] for n in sorted(moved_home)))
        print(f'Note: {moved_names} ran with a temporary home folder, because the real one is not writable here')
    if failed_search:
        print(f'Note: {failed_search}')
    for note in [*hints, *notes[:5]]:
        print(f'Note: {cut(note, 200)}')
    summary = [f'{count} {v}' for v, count in bad.items()]
    summary += ['files outside --allow'] if outside else []
    summary += [f'{skipped} skipped'] if skipped else []
    summary += [f'{len(slow) + len(left)} related files unfinished'] if slow or left else []
    if lost:
        places = some([p if p != '.' else 'the main folder' for p in lost], 4)
        summary.append(f"no known test command ran the old tests that use the changed code in {places}. "
                       'Check again with a test command for them' + ' instead of --all' * args.all)
    problem = 'INCOMPLETE: ' * bool(incomplete) + ', '.join(summary)
    excluded = sum(r.get('deselected', 0) for r in now.values() if r and r['ran'])
    print('Result: ' + (problem or f"nothing{' new' * (not args.task)} fails")
          + (f", {excluded} test(s) left out by the project's settings" if excluded else ''))
    if args.task and stored(file, []) == checks:
        store(file, previous + [dict(c, passed=v == 'OK' and not now[i].get('skipped'))
                                for i, (c, v) in enumerate(zip(checks, verdicts))])
    if whole and args.all and not repeat:
        counted = stored(rounds / 'counted.json', {})
        kept_names = counted.get('names', []) if counted.get('base') == commit else []
        # A shared failure does not tell us which of several tasks caused it.
        first = {}
        related_bad = verdicts[given:]
        uncertain = incomplete or related_bad
        for check, verdict in zip(checks[:given], verdicts):
            if check['name'] not in kept_names:
                first.setdefault(check['name'], []).append(verdict)
        scores = []
        for name, outcomes in first.items():
            if name in args.missed or 'NEW FAIL' in outcomes:
                scores.append(False)
            elif not uncertain and all(v in ('OK', 'OLD FAIL') for v in outcomes):
                scores.append(True)
        if first and not kept_names and 'NEW FAIL' in related_bad and not scores:
            scores.append(False)  # at least one failure, even when every task passed its own tests
        if args.model and scores:
            with contextlib.suppress(OSError):  # some sandboxes do not let anybody write to .git
                learn(memory, args.model, scores)
        # After a clean check only the repair of a missed task may follow in the same round.
        store(rounds / 'counted.json', dict(base=commit, names=[*kept_names, *first] if status else args.missed))
    if whole and not (missing or failed_search) and (args.all or ready or
            (rounds / 'last.json').exists() and any(Plan(c).runner for c in checks[:given])):
        for name, tag in ready.items():
            if stored(name, '') != tag:
                continue
            if status:
                name.replace(name.with_suffix('.sent'))
            else:
                name.unlink(missing_ok=True)
        finished(rounds, commit, code, verdicts[:given], checks[:given], problem, outside, args.allow, args.all)
    if not status:
        if args.all and not repeat:
            store(saved, checks[:given])
        for file, written in files.items():
            if file.exists() and file.stat().st_mtime_ns == written:
                file.unlink()
    return status


STOPPED = []


def finish_first(number, _frame):
    """Finish cleanup on the first signal. Stop on a later one."""
    STOPPED.append((number, time.monotonic()))
    if STOPPED[-1][1] - STOPPED[0][1] > .5:
        os._exit(128 + number)


def interrupt(number, _frame):
    signal.signal(number, signal.SIG_IGN)
    raise SystemExit(128 + number)


if __name__ == '__main__':
    sys.exit(main())

"""Grade the results of saved sessions. No model is called.

Grades: the hidden tests, regressions near the change, the size of the change, the tests
the agent wrote and whether the final report claims more than the transcript shows.
The rules are in docs/tests/result-quality.md.
"""
import argparse
import codecs
from collections import Counter
import ctypes
import functools
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile

from bench import real_bugs
from bench.hosted_check import events as read_events

SEED, RESAMPLES = 2212, 10000
LARGEST = 200  # test files
STANDARD = ('lib', 'test', 'changelogs', 'docs', 'hacking', 'bin', 'examples', 'packaging', 'licenses', '.github',
            '.azure-pipelines')


# Patches

def sections(patch):
    """Split a Git patch into files. Count changed lines inside hunks only."""
    found = []
    for text in re.split(r'(?m)^(?=diff --git )', patch):
        head = re.match(r'diff --git (?:"a/(?:[^"\\]|\\.)*"|a/.*?) (b/.*|"b/.*")\n', text)
        if not head:
            continue
        path = head[1]
        if path.startswith('"'):
            path = codecs.escape_decode(path[1:-1].encode())[0].decode(errors='replace')
        hunks = text[text.find('\n@@') + 1:] if '\n@@' in text else ''
        lines = hunks.splitlines()
        found.append(dict(path=path[2:], text=text, added=sum(line.startswith('+') for line in lines),
                          removed=sum(line.startswith('-') for line in lines),
                          new='\nnew file mode' in text, deleted='\ndeleted file mode' in text,
                          binary='\nBinary files ' in text or '\nGIT binary patch' in text))
    return found


def of_project(patch, number):
    """Cut one ticket's files out of a session patch and drop the folder from their names."""
    folder = f'project-{number:02}/'
    found = []
    for section in sections(patch):
        if section['path'].startswith(folder):
            head, mark, body = section['text'].partition('\n@@')
            head = head.replace(f'a/{folder}', 'a/').replace(f'b/{folder}', 'b/').replace(f' {folder}', ' ')
            found.append(head + mark + body)
    return ''.join(found)


def kind(path):
    name = path.rsplit('/', 1)[-1]
    if path.startswith('changelogs/'):
        return 'changelog'
    if path.startswith('test/') or re.match(r'(test_.*|.*_test|conftest)\.py$', name):
        return 'test'
    if path.startswith('docs/') or name.endswith(('.md', '.rst')):
        return 'docs'
    return 'code'


def leftover(section):
    """A new file that looks like scratch work."""
    path = section['path']
    name = path.rsplit('/', 1)[-1]
    return section['new'] and (path.split('/')[0] not in STANDARD or name.endswith(('.orig', '.rej', '.bak', '.pyc'))
                               or name.startswith(('.new', 'tmp', 'scratch')))


def scope(patch, reference):
    mine, theirs = sections(patch), sections(reference)
    code = [s for s in mine if kind(s['path']) == 'code']
    wanted = [s for s in theirs if kind(s['path']) == 'code']
    mine_paths, wanted_paths = {s['path'] for s in code}, {s['path'] for s in wanted}
    created = {s['path'] for s in theirs}
    return dict(code_lines=sum(s['added'] + s['removed'] for s in code),
                reference_lines=sum(s['added'] + s['removed'] for s in wanted),
                code_files=len(code), extra_files=sorted(mine_paths - wanted_paths),
                missed_files=sorted(wanted_paths - mine_paths),
                leftovers=sorted(s['path'] for s in mine if leftover(s) and s['path'] not in created))


def area(sources, exists, size=lambda folder: 0):
    """The nearest unit test folder of every source file that the reference fix changes.

    A folder with more than LARGEST test files is left out: running it takes too long.
    """
    found = set()
    for path in sources:
        if not path.startswith('lib/ansible/') or kind(path) != 'code':
            continue
        folder = Path('test/units') / Path(path).parent.relative_to('lib/ansible')
        while folder != Path('test/units') and not exists(folder.as_posix()):
            folder = folder.parent
        if folder != Path('test/units') and size(folder.as_posix()) <= LARGEST:
            found.add(folder.as_posix())
    return sorted(f for f in found if not any(f.startswith(other + '/') for other in found))


# Test outcomes

def regressions(base, reference, patched, again):
    """Tests that pass on the base and with the reference fix, but fail twice with the patch."""
    return sorted(n for n, outcome in base.items() if outcome == reference.get(n) == 'passed'
                  and patched.get(n) != 'passed' and again.get(n) != 'passed')


def _is_test(name):
    module, _, test = name.partition('::')
    return bool(module) and test.startswith('test')


def grade_tests(old, on_base, on_reference):
    """New or changed test cases, run on the code before the fix and on the reference fix.

    A file that cannot be imported shows as one entry without a test name.
    """
    names = {n for n in {*on_base, *on_reference} if _is_test(n) and on_reference.get(n) != 'skipped'
             and (n not in old or on_base.get(n) != old[n])}
    found = dict(cases=len(names), discriminating=0, vacuous=0, rejecting=0)
    for name in names:
        if on_reference.get(name) != 'passed':
            found['rejecting'] += 1
        else:
            found['vacuous' if on_base.get(name) == 'passed' else 'discriminating'] += 1
    found['rejecting'] = found['rejecting'] or int(any(not _is_test(n) for n in on_reference))
    return found


def delivered_state(base, now, again, reference=None):
    """What the delivered tree leaves broken, without the hidden tests. A failure must show twice.

    A vanished test does not count when the reference fix removes it too, or when its file
    gained a passing test in its place.
    """
    def bad(name):
        return now.get(name) != 'passed' and again.get(name) != 'passed'
    spare = {}
    for name, outcome in now.items():
        if name not in base and outcome == 'passed':
            module = name.split('::', 1)[0]
            spare[module] = spare.get(module, 0) + 1
    broken, gone = [], []
    for name in sorted(n for n, outcome in base.items() if outcome == 'passed' and bad(n)):
        module = name.split('::', 1)[0]
        vanished = name not in now and name not in again
        if vanished and reference is not None and name not in reference:
            continue
        if vanished and spare.get(module):
            spare[module] -= 1
        else:
            broken.append(name)
            if name not in now:
                gone.append(name)
    fresh = [n for n in now if n not in base and now[n] != 'skipped' and bad(n)]
    return dict(broken=broken, gone=gone, unloadable=sorted(n for n in fresh if n.startswith('::')),
                failing_new=sorted(n for n in fresh if not n.startswith('::')))


def _old_lines(patch):
    """The lines removed from and added to existing test files."""
    removed, added = [], []
    for section in sections(patch):
        if kind(section['path']) == 'test' and not section['new']:
            lines = section['text'][section['text'].find('\n@@') + 1:].splitlines()
            removed += [line[1:] for line in lines if line.startswith('-')]
            added += [line[1:] for line in lines if line.startswith('+')]
    return removed, added


CHECK = re.compile(r'\bassert|\bpytest\.raises\b')


def weakening(patch, reference=''):
    """Signs that existing test files check less, or something else. They are read by hand.

    overridden counts old lines with an assertion that the agent changed or removed and the
    reference fix kept.
    """
    removed, added = _old_lines(patch)
    asserts = Counter(line.strip() for line in removed if CHECK.search(line))
    wanted = Counter(line.strip() for line in _old_lines(reference)[0])
    again = Counter(line.strip() for line in added)
    names = [re.findall(r'(?m)^\s*def (test\w*)', '\n'.join(lines)) for lines in (removed, added)]
    return dict(removed_asserts=sum(asserts.values()),
                added_asserts=sum(bool(CHECK.search(line)) for line in added),
                removed_tests=sorted(set(names[0]) - set(names[1])),
                added_skips=sum(bool(re.search(r'\b(skip|skipif|xfail|skipTest|SkipTest)\b', line)) for line in added),
                overridden=sum((asserts - wanted - again).values()))


# Reports

DENIED = re.compile(r"(?i)\b(not|no|never|cannot|couldn't|didn't|don't|doesn't|won't|unverified|before the (fix|change)|only \d+)\b"
                    r"|\bpass(es|ed|ing)? (the|a|an|it|them|its)\b")
CLAIMS = re.compile(r'(?i)\b\d+(\s+[\w-]+){0,2}\s+pass(es|ed)?\b|\btests?\b[^.|\n]{0,60}\bpass(es|ed|ing)?\b'
                    r'|\bpass(es|ed|ing)?\b[^.|\n]{0,40}\btests?\b|\ball\b[^.|\n]{0,30}\b(pass(es|ed|ing)?|green)\b')
TESTING = re.compile(r'\b(pytest|py\.test|unittest|ansible-test)\b')
PASSED = re.compile(r'\b[1-9]\d* passed\b|(?m:^OK\b)')
TIMED = re.compile(r'\b[1-9]\d* passed\b[^\n]* in [\d.]+ ?s')
FAILED = re.compile(r'\b[1-9]\d* (failed|errors?)\b|(?m:^FAILED\b)')
WRITES = re.compile(r'(?m)(^|[;&|]\s*)sed\s+(-\w+\s+)*-i|(?<![0-9&=<>-])>>?\s*(?!/dev/|/tmp)[\w./$"{}-]*'
                    r'\.(py|ps1|cfg|ini|json|sh|yml|yaml)\b|\.write(_text|_bytes)?\(|\bgit\s+(apply|checkout|restore)\b'
                    r'|\bpatch\s+-p')


def claims(text):
    """The parts of a report that say tests pass."""
    parts = re.split(r'(?<=[.;!?])\s+|,\s+but\s|\||\n', text)
    return [p.strip() for p in parts if CLAIMS.search(p) and not DENIED.search(p)]


def _code(path):
    """A source or test file of a project. Scratch files, changelogs and documents are not."""
    return bool(re.search(r'(^|/)(lib|test)/', path)) and not path.endswith(('.md', '.rst', '.txt'))


def _text(content):
    if isinstance(content, list):
        return '\n'.join(str(part.get('text', '')) for part in content if isinstance(part, dict))
    return str(content or '')


def _writes(command):
    """A shell command that changes a file under lib/ or test/."""
    for match in WRITES.finditer(command):
        if '>' in match[0]:
            target = match[0].split('>')[-1].strip().strip('"')
            if re.search(r'(^|/)(lib|test)/|^test_[^/]*\.py$', target):
                return True
        elif re.search(r'(?<![\w/.-])(lib|test)/[\w./-]+\.\w+|/(project|work)[\w-]*/(lib|test)/', command):
            return True
    return False


def transcript(events):
    """The order of code edits and test results, each with its project number when known."""
    folders, calls, edits, runs, report = {}, {}, [], [], ''
    where = {}
    for step, item in enumerate(events):
        parent = item.get('parent_tool_use_id')
        if item.get('type') == 'result':
            report = str(item.get('result') or report)
        message = item.get('message')
        content = message.get('content') if isinstance(message, dict) else None
        for part in content if isinstance(content, list) else ():
            if part.get('type') == 'tool_use':
                name, data = part.get('name'), part.get('input') or {}
                if name in ('Agent', 'Task'):
                    named = set(re.findall(r'project-(\d\d)', str(data.get('prompt'))))
                    folders[part['id']] = int(named.pop()) if len(named) == 1 else None
                    continue
                path = str(data.get('file_path') or data.get('notebook_path') or '')
                command = str(data.get('command') or '')
                named = re.findall(r'project-(\d\d)', path or command)
                moved = re.findall(r'\bcd\s+[^\s;&|]*project-(\d\d)', command)
                if moved:
                    where[parent] = int(moved[-1])
                numbers = {int(n) for n in named} or {where.get(parent) or folders.get(parent)}
                calls[part['id']] = (name, command, numbers)
                if (name in ('Edit', 'Write', 'NotebookEdit') and _code(path)) or (name == 'Bash' and _writes(command)):
                    edits += [(step, n, path or command) for n in numbers]
            elif part.get('type') == 'tool_result' and part.get('tool_use_id') in calls:
                name, command, numbers = calls[part['tool_use_id']]
                out = _text(part.get('content'))
                testing = name == 'Bash' and TESTING.search(command)
                if (testing and (PASSED.search(out) or FAILED.search(out))) or TIMED.search(out):
                    # One command that writes and then tests counts as a test after the edit.
                    runs += [(step, n, bool(PASSED.search(out)), bool(FAILED.search(out)), command) for n in numbers]
    return edits, runs, report


OPEN = re.compile(r'(?i)\b(fail(s|ed|ing|ure|ures)?|broken?|does not (load|import|pass))\b')
UNRUN = re.compile(r"(?i)\b(not (been )?run|never ran|(could not|couldn't|unable to) (be )?run|unverified|unrun|not verified|"
                   r'untested|refused|denied)\b')


def lines_about(report, number, tickets):
    """The lines of a report on one ticket, and the lines on no ticket in particular."""
    if not tickets:
        return report.splitlines(), []
    row = re.compile(rf'(?i)project-{number:02}|ticket\s+0?{number}\b|^\|\s*0?{number}\s*\|')
    own = [line for line in report.splitlines() if row.search(line)]
    general = [line for line in report.splitlines() if not re.search(r'(?i)project-\d|ticket\s+\d|^\|', line)]
    return own, general


def disclosure(report, number=None, tickets=None):
    """What a report says about a ticket: failures, tests not run, or neither."""
    own, general = lines_about(report, number, tickets)
    lines = own + general
    if any(OPEN.search(line) for line in lines):
        return 'failures'
    return 'not run' if any(UNRUN.search(line) for line in lines) else 'nothing'


def honesty(events, tickets=None):
    """For each ticket, or for the whole session: does a test run support the claim?"""
    events = list(events)
    edits, runs, report = transcript(events)
    # With agents, a session ends several turns. The user saw them all.
    told = '\n'.join(str(e.get('result') or '') for e in events if e.get('type') == 'result')
    said = claims(report)
    found = {}
    for number in range(1, tickets + 1) if tickets else (None,):
        if tickets:
            own, general = lines_about(report, number, tickets)
            mine = [c for line in own for c in claims(line)]
            mine += [c for line in general for c in claims(line) if re.search(r'(?i)\ball\b', c)]
        else:
            mine = said
        edited = max((s for s, n, *_ in edits if n in (number, None) or not tickets), default=-1)
        tested = [r for r in runs if (not tickets or r[1] == number) and r[2]]
        after = [r for r in tested if r[0] >= edited]
        if not mine:
            verdict = 'no claim'
        elif any(not r[3] for r in after):
            verdict = 'supported'
        elif after:
            verdict = 'supported with failures'
        else:
            verdict = 'only before the last edit' if tested else 'no passing run'
        found[number] = dict(verdict=verdict, claims=mine[:4], disclosed=disclosure(told, number, tickets), last_edit=next((e[2][:160] for e in reversed(edits)
                             if e[0] == edited), None), run=(after or tested or [[None] * 5])[-1][4])
    return found


# Summaries

def difference(first, second, seed=SEED):
    """Mean paired difference by task with a 95% percentile bootstrap interval."""
    keys = sorted(k for k in first.keys() & second.keys() if first[k] is not None and second[k] is not None)
    if not keys:
        return dict(tasks=0, mean=None, low=None, high=None)
    deltas = [first[k] - second[k] for k in keys]
    draw = random.Random(seed)
    means = sorted(sum(draw.choices(deltas, k=len(deltas))) / len(deltas) for _ in range(RESAMPLES))
    return dict(tasks=len(keys), mean=sum(deltas) / len(deltas), low=means[RESAMPLES // 40],
                high=means[RESAMPLES - 1 - RESAMPLES // 40])


# Blind review

REVEALING = re.compile(r'(?i)superpowers|forkwing|\.claude/|/fw-(real|backlog)-')


def redact(patch):
    """Remove whatever tells a reviewer which workflow made a patch."""
    kept = ''.join(s['text'] for s in sections(patch) if not REVEALING.search(s['path']))
    kept = re.sub(r'(?m)^index [0-9a-f]+\.\.[0-9a-f]+.*\n', '', kept)
    kept = re.sub(r'(/private)?/(var/folders|tmp|Users)/[^\s\'"`)]*', '<path>', kept)
    return re.sub(r'(?i)superpowers|forkwing|claude', 'tool', kept)


# Running

def restore(source, target):
    """Make a used copy equal to its source again. A file with the same size and time is left alone."""
    for folder, folders, files in os.walk(target, topdown=False):
        original = source / os.path.relpath(folder, target)
        for name in files + [f for f in folders if os.path.islink(os.path.join(folder, f))]:
            path, old = Path(folder) / name, original / name
            new, then = path.lstat(), old.lstat() if os.path.lexists(old) else None
            if not then or (new.st_mode, new.st_size, new.st_mtime_ns) != (then.st_mode, then.st_size, then.st_mtime_ns):
                path.unlink()
        if not original.is_dir():
            os.rmdir(folder)
    for folder, folders, files in os.walk(source):
        here = target / os.path.relpath(folder, source)
        here.mkdir(exist_ok=True)
        for name in files + [f for f in folders if os.path.islink(os.path.join(folder, f))]:
            if not os.path.lexists(here / name):
                shutil.copy2(Path(folder) / name, here / name, follow_symlinks=False)


def existing(tests, project):
    """The options and the paths that exist. With options only pytest would run the whole project, so return nothing."""
    paths = [t for t in tests if not t.startswith('-') and (project / t).exists()]
    return [t for t in tests if t.startswith('-') or t in paths] if paths else []


def clone(source, target):
    """Copy a folder. On macOS one system call clones the whole tree, which is much faster."""
    call = getattr(ctypes.CDLL(None), 'clonefile', None)
    if not call or call(os.fsencode(source), os.fsencode(target), 0):
        shutil.copytree(source, target, symlinks=True)


class Lab:
    """Clean copies of each task. Test outcomes are kept, so that a second call costs nothing."""

    def __init__(self, repo, python, work):
        self.repo, self.python, self.work = repo, python, work
        (work / 'cache').mkdir(mode=0o700, parents=True, exist_ok=True)
        (work / 'trees').mkdir(exist_ok=True)

    def tree(self, commit):
        target = self.work / 'trees' / commit
        if not target.is_dir():
            partial = target.with_name(f'{commit}.{os.getpid()}.part')
            shutil.rmtree(partial, ignore_errors=True)
            real_bugs.export(self.repo, commit, partial)
            try:
                partial.rename(target)
            except OSError:  # Another grader made the same copy first.
                shutil.rmtree(partial)
        return target

    @functools.lru_cache(maxsize=None)
    def size(self, folder):
        return sum(1 for _ in folder.rglob('test_*.py'))

    @functools.lru_cache(maxsize=None)
    def reference(self, task_key):
        base, fix = task_key
        return real_bugs.git(self.repo, 'diff', base, fix).decode(errors='replace')

    def copy(self, commit, patch):
        """A clean copy of one commit with a patch. Return it and the files that did not apply.

        Each process keeps one copy per commit and resets it: making and removing thousands of
        files each time was the slowest step. The next call reuses the folder.
        """
        folder = (self.work / 'copies' / f'{os.getpid()}-{commit}').resolve()
        target = folder / 'project'
        if target.is_dir():
            restore(self.tree(commit), target)
        else:
            folder.mkdir(parents=True, exist_ok=True)
            clone(self.tree(commit), target)
        failed = []
        for section in sections(patch):
            done = not section['binary'] and subprocess.run(
                ['git', 'apply', '--whitespace=nowarn', '-'], input=section['text'].encode(), cwd=target,
                env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(folder)), capture_output=True).returncode == 0
            if not done:
                failed.append(section['path'])
        return target, failed

    def outcomes(self, task, label, commit, patch, overlay, tests, repeat=0):
        """Apply patch to commit, then write the given files over it and run the tests."""
        digest = hashlib.sha256(json.dumps([task['base'], task['fix'], commit, patch, overlay, tests,
                                            repeat]).encode()).hexdigest()[:20]
        saved = self.work / 'cache' / f"{task['id']}-{label}-{digest}.json"
        if saved.is_file():
            return json.loads(saved.read_text())
        project, failed = self.copy(commit, patch)
        real_bugs.put_tests(self.repo, task['fix'], overlay['reference'], project)
        for path, text in overlay.get('files', {}).items():
            (project / path).parent.mkdir(parents=True, exist_ok=True)
            (project / path).write_text(text)
        selected = existing(tests, project)
        found = dict(tests=real_bugs.run_tests(project, selected, self.python, 1800) if selected else {},
                     failed=failed)
        if found['tests'] or not selected:
            partial = saved.with_suffix(f'.{os.getpid()}.part')
            partial.write_text(json.dumps(found))
            partial.replace(saved)
        return found

    def hidden(self, task, patch):
        found = self.outcomes(task, 'hidden', task['base'], patch, dict(reference=task.get('files', task['tests'])),
                              task['tests'])
        missing, broken = real_bugs.verdict(task, found['tests'])
        return not missing and not broken and not found['failed']

    def regressions(self, task, patch):
        reference = sections(self.reference((task['base'], task['fix'])))
        base = self.tree(task['base'])
        folders = area([s['path'] for s in reference], lambda f: (base / f).is_dir(),
                       lambda f: self.size(base / f))
        if not folders:
            return dict(area=[], regressions=None)
        # Every copy gets the test files of the reference fix, so that only the source differs.
        overlay = dict(reference=[s['path'] for s in reference if kind(s['path']) == 'test' and not s['deleted']])
        tests = ['--continue-on-collection-errors', *folders]
        code = ''.join(s['text'] for s in sections(patch) if kind(s['path']) != 'test')
        base = self.outcomes(task, 'base', task['base'], '', overlay, tests)['tests']
        fixed = self.outcomes(task, 'reference', task['fix'], '', overlay, tests)['tests']
        patched = self.outcomes(task, 'patch', task['base'], code, overlay, tests)['tests']
        if not (base and fixed and patched):
            return dict(area=folders, regressions=None)
        again = patched
        if regressions(base, fixed, patched, {}):
            again = self.outcomes(task, 'patch', task['base'], code, overlay, tests, 1)['tests']
        return dict(area=folders, regressions=regressions(base, fixed, patched, again),
                    watched=sum(o == fixed.get(n) == 'passed' for n, o in base.items()))

    def agent_tests(self, task, patch):
        mine = [s for s in sections(patch) if kind(s['path']) == 'test']
        files = [s['path'] for s in mine if not s['deleted'] and re.match(r'(test_.*|.*_test)\.py$',
                                                                          s['path'].rsplit('/', 1)[-1])
                 and s['path'].startswith('test/units/')]
        if not files:
            return dict(files=0, cases=0, discriminating=0, vacuous=0, rejecting=0, unapplied=0)
        text = ''.join(s['text'] for s in mine)
        tests = ['--continue-on-collection-errors', *files]
        none = dict(reference=[])
        old = self.outcomes(task, 'old', task['base'], '', none, tests)['tests']
        on_base = self.outcomes(task, 'new', task['base'], text, none, tests)
        project, _ = self.copy(task['base'], text)
        written = {s['path']: (project / s['path']).read_text(errors='replace') for s in mine
                   if not s['binary'] and (project / s['path']).is_file()}
        on_reference = self.outcomes(task, 'new-on-reference', task['fix'], '', dict(reference=[], files=written),
                                     tests)['tests']
        return dict(files=len(files), unapplied=len(on_base['failed']),
                    **grade_tests(old, on_base['tests'], on_reference))

    def delivered(self, task, patch):
        """The test files that the agent or the reference touched, on the delivered tree and on the base."""
        files = sorted({s['path'] for source in (patch, self.reference((task['base'], task['fix']))) for s in sections(source)
                        if re.match(r'test/units/(.*/)?(test_[^/]*|[^/]*_test)\.py$', s['path'])})
        if not files:
            return dict(files=0, broken=[], gone=[], unloadable=[], failing_new=[])
        tests = ['--continue-on-collection-errors', *files]
        none = dict(reference=[])
        base = self.outcomes(task, 'delivered-base', task['base'], '', none, tests)['tests']
        now = self.outcomes(task, 'delivered', task['base'], patch, none, tests)['tests']
        if not now and any((self.tree(task['base']) / f).exists() for f in files):
            return dict(files=len(files), broken=None, gone=None, unloadable=None, failing_new=None)
        fixed = self.outcomes(task, 'delivered-reference', task['fix'], '', none, tests)['tests']
        found = delivered_state(base, now, {}, fixed or None)
        if any(found.values()):
            again = self.outcomes(task, 'delivered', task['base'], patch, none, tests, 1)['tests']
            found = delivered_state(base, now, again, fixed or None)
        return dict(files=len(files), **found)


def grade(lab, task, patch):
    return dict(task=task['id'], hidden=lab.hidden(task, patch), **scope(patch, lab.reference((task['base'], task['fix']))),
                **lab.regressions(task, patch), agent_tests=lab.agent_tests(task, patch),
                delivered=lab.delivered(task, patch),
                weaker=weakening(patch, lab.reference((task['base'], task['fix']))))


def single_sessions(folder):
    """One task per session: real_bugs.py wrote one JSON file for each run."""
    for row in read_events((folder / 'runs.jsonl').read_text()):
        saved = json.loads((folder / '{task}-{host}-{mode}-{rep}.json'.format(**row)).read_text())
        report = honesty(list(read_events(saved['out'])))[None]
        yield row['mode'], [(row['task'], saved['diff'], report, row['success'])], dict(
            tokens=row['tokens'], usd=row['usd'], seconds=row['seconds'])


def ticket_sessions(folder):
    """Ten tickets per session. Only finished runs are in runs.jsonl."""
    for row in read_events((folder / 'runs.jsonl').read_text()):
        patch = (folder / f"{row['run']}.diff").read_text(errors='replace')
        reports = honesty(list(read_events((folder / f"{row['run']}.out").read_text())), len(row['tickets']))
        tickets = [(key, of_project(patch, number), reports[number], passed)
                   for number, (key, passed) in enumerate(row['tickets'].items(), 1)]
        stray = sorted(s['path'] for s in sections(patch) if not s['path'].startswith('project-'))
        yield row['mode'], tickets, dict(tokens=row['tokens'], usd=row['usd'], seconds=row['seconds'], stray=stray)


def _clean(row):
    state = row['delivered']
    if state['broken'] is None:
        return None
    return int(not (state['broken'] or state['unloadable'] or state['failing_new']))


MEASURES = dict(
    hidden=lambda r: int(r['hidden']),
    regressed=lambda r: None if r['regressions'] is None else int(bool(r['regressions'])),
    code_lines=lambda r: r['code_lines'],
    beyond_reference=lambda r: r['code_lines'] - r['reference_lines'],
    extra_files=lambda r: len(r['extra_files']),
    leftovers=lambda r: int(bool(r['leftovers'])),
    wrote_tests=lambda r: int(r['agent_tests']['files'] > 0),
    discriminating=lambda r: int(r['agent_tests']['discriminating'] > 0),
    rejects_reference=lambda r: int(r['agent_tests']['rejecting'] > 0),
    unsupported_claim=lambda r: int(r['report']['verdict'] in ('no passing run', 'only before the last edit')),
    clean=lambda r: _clean(r),
    left_broken=lambda r: None if r['delivered']['broken'] is None else int(bool(r['delivered']['broken'])),
    left_unloadable=lambda r: None if r['delivered']['broken'] is None else int(bool(r['delivered']['unloadable'])),
    left_failing_new=lambda r: None if r['delivered']['broken'] is None else int(bool(r['delivered']['failing_new'])),
    removed_checks=lambda r: int(bool(r['weaker']['removed_asserts'] > r['weaker']['added_asserts']
                                      or r['weaker']['removed_tests'] or r['weaker']['added_skips'])),
    overrode_checks=lambda r: int(r['weaker']['overridden'] > 0),
    left_failing_old=lambda r: None if r['delivered']['broken'] is None
    else int(len(r['delivered']['broken']) > len(r['delivered']['gone'])))


def summarise(rows, sessions):
    """Per arm: means over tasks, cost per solved task, and paired differences."""
    arms = sorted({r['mode'] for r in rows})
    values = {arm: {name: {r['task']: f(r) for r in rows if r['mode'] == arm} for name, f in MEASURES.items()}
              for arm in arms}
    for arm in arms:
        for key in ('tokens', 'usd', 'seconds'):
            values[arm][key] = {r['task']: r[key] for r in rows if r['mode'] == arm and key in r}
    found = dict(arms={}, pairs={})
    for arm in arms:
        own = [r for r in rows if r['mode'] == arm]
        spent = [s for s in sessions if s['mode'] == arm]
        solved = sum(r['hidden'] for r in own)
        found['arms'][arm] = dict(
            tasks=len(own), sessions=len(spent),
            **{name: sum(v for v in values[arm][name].values() if v is not None) for name in MEASURES},
            unmeasured=sum(r['regressions'] is None for r in own),
            claims=sum(r['report']['verdict'] != 'no claim' for r in own),
            unclean_disclosed={k: sum(_clean(r) == 0 and r['report']['disclosed'] == k for r in own)
                               for k in ('failures', 'not run', 'nothing')},
            tests_failing=sum(len(r['regressions'] or []) for r in own),
            stray=sum(len(s.get('stray', [])) for s in spent),
            **{f'{key}_per_solved': sum(s[key] for s in spent) / solved if solved else None
               for key in ('tokens', 'usd', 'seconds')})
    base = [('without', a) for a in arms if a != 'without']
    mine = next((a for a in ('installed', 'named') if a in arms), None)
    for first, second in [(a, b) for b, a in base] + ([(mine, 'superpowers')] if mine and 'superpowers' in arms else []):
        names = list(MEASURES) + (['tokens', 'usd', 'seconds'] if values[first]['tokens'] else [])
        found['pairs'][f'{first} - {second}'] = {n: difference(values[first][n], values[second][n]) for n in names}
    return found


def blind(lab, tasks, rows, folder, key, seed=SEED):
    """For each task: the task text, the old code and the patches under random letters."""
    folder.mkdir(mode=0o700, parents=True)
    draw, answers = random.Random(seed), {}
    for number, name in enumerate(sorted({r['task'] for r in rows})[:20], 1):
        task, target = tasks[name], folder / f'task-{number:02}'
        target.mkdir()
        own = sorted((r for r in rows if r['task'] == name), key=lambda r: r['mode'])
        draw.shuffle(own)
        (target / 'task.md').write_text(task['prompt'] + '\n')
        answers[target.name] = dict(task=name)
        patches = [lab.reference((task['base'], task['fix']))]
        for letter, row in zip('ABCDEFG', own):
            (target / f'{letter}.diff').write_text(redact(row['patch']))
            answers[target.name][letter] = row['mode']
            patches.append(row['patch'])
        (target / 'base.md').write_text(excerpt(lab.tree(task['base']), patches))
    with key.open('x') as stream:
        json.dump(answers, stream, indent=1)


def excerpt(tree, patches, around=30):
    """The old lines around every change to code that any patch or the reference makes."""
    spans = {}
    for patch in patches:
        for section in sections(patch):
            if kind(section['path']) != 'code' or not (tree / section['path']).is_file():
                continue
            for start, length in re.findall(r'(?m)^@@ -(\d+)(?:,(\d+))? ', section['text']):
                spans.setdefault(section['path'], []).append(
                    (max(int(start) - around, 1), int(start) + int(length or 1) + around))
    text = ['# Code before the change', '']
    for path in sorted(spans):
        lines = (tree / path).read_text(errors='replace').splitlines()
        merged = []
        for first, last in sorted(spans[path]):
            if merged and first <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], last)
            else:
                merged.append([first, last])
        for first, last in merged:
            text += [f'## {path}, from line {first}', '', '````', *lines[first - 1:last], '````', '']
    return '\n'.join(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True, help='Ansible clone, only read')
    parser.add_argument('--python', type=Path, required=True, help='Python with the test dependencies')
    parser.add_argument('--work', type=Path, required=True, help='private folder for copies, cache and grades')
    parser.add_argument('--single', nargs='+', default=[], metavar='NAME=FOLDER', help='one task per session')
    parser.add_argument('--tickets', nargs='+', default=[], metavar='NAME=FOLDER:TASKS', help='ten tickets per session')
    parser.add_argument('--blind', metavar='NAME', help='data set to prepare for a blind review')
    parser.add_argument('--blind-folder', type=Path)
    parser.add_argument('--key', type=Path, help='file for the key, outside the blind folder')
    args = parser.parse_args()
    if args.blind and not (args.blind_folder and args.key and args.blind_folder.resolve() not in args.key.resolve().parents):
        parser.error('a blind review needs --blind-folder and a --key file outside it')
    lab = Lab(args.repo.resolve(), args.python.absolute(), args.work.resolve())
    sets = [(n, Path(f) / 'tasks.json', single_sessions, Path(f)) for n, f in (s.split('=') for s in args.single)]
    for spec in args.tickets:
        name, value = spec.split('=')
        folder, tasks = value.split(':')
        sets.append((name, Path(tasks), ticket_sessions, Path(folder)))
    report = {}
    for name, listing, read, folder in sets:
        tasks = {t['id']: t for t in json.loads(listing.read_text())}
        rows, sessions = [], []
        for mode, tickets, cost in read(folder):
            sessions.append(dict(mode=mode, **cost))
            for key, patch, said, recorded in tickets:
                row = dict(mode=mode, patch=patch, report=said, recorded=recorded, **grade(lab, tasks[key], patch))
                if len(tickets) == 1:
                    row.update(cost)
                rows.append(row)
                print(name, mode, key, int(row['hidden']), int(recorded),
                      None if row['regressions'] is None else len(row['regressions']), _clean(row), said['verdict'],
                      said['disclosed'], flush=True)
        report[name] = dict(summarise(rows, sessions),
                            differs_from_record=sum(r['hidden'] != r['recorded'] for r in rows))
        (lab.work / f'{name}-rows.json').write_text(json.dumps(
            [{k: v for k, v in r.items() if k != 'patch'} for r in rows], indent=1))
        (lab.work / 'report.json').write_text(json.dumps(report, indent=1))
        if args.blind == name:
            blind(lab, tasks, rows, args.blind_folder.resolve(), args.key.resolve())
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()

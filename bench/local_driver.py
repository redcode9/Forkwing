"""Try a request on a small Python project with a local chat server."""
import argparse
import ast
import difflib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
from urllib.parse import urlsplit

PARTS = ('focus', 'split', 'blocks', 'grammar', 'cache', 'short', 'feedback', 'restart', 'sample',
         'quick', 'plain')
SKIP = {'venv', 'node_modules', 'build', 'vendor', 'dist', '__pycache__', 'target'}
TEXT = {'type': 'string'}


def snapshot(root):
    files, size = {}, 0
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in SKIP)
        for name in sorted(names):
            p = Path(folder) / name
            if name.startswith('.') or p.suffix not in ('.md', '.py', '.json'):
                continue
            if p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1:
                raise ValueError('unsupported file link or device')
            size += p.stat().st_size
            if size > 4_000_000 or len(files) >= 500:
                raise ValueError('project too large for this trial')
            files[p.relative_to(root).as_posix()] = p.read_bytes().decode()
    return files


def is_test(path):
    p = Path(path)
    return p.suffix == '.py' and (p.name.startswith('test') or p.stem.endswith('_test'))


def context(files, task, without):
    """Rank whole files. Include linked instructions and callers in the search."""
    def words(s):
        return set(re.findall('[a-z0-9]{3,}', s.lower()))

    def ranked(query, paths):
        terms = words(query)
        def score(p):
            return (100 * (p in query) + 10 * len(words(p) & terms)
                    + len(words(files[p]) & terms))
        return sorted(paths, key=lambda p: (0 if without == 'focus' else -score(p), p))

    docs = [p for p in files if p.endswith('.md')]
    chosen = []
    while docs and len(chosen) < 4:
        query = task + '\n' + '\n'.join(files[p] for p in chosen)
        name = ranked(query, docs)[0]
        if len(chosen) and name not in query and any(p in task for p in chosen):
            break
        chosen.append(name)
        docs.remove(name)
    spec = '\n'.join(files[p] for p in chosen)
    if len(spec) + len(task) > 5000:
        raise ValueError('request and linked documents too long')
    requirements = []
    for text in [task] + [files[p] for p in chosen]:
        for line in re.split(r'(?m)^\s*(?:[-*]|\d+[.)]) +', text)[1:]:
            requirements.append(line.strip().split('\n\n')[0])
    if not requirements or without == 'split':
        requirements = [task]
    if len(requirements) > 12:
        raise ValueError('too many requirements for this trial')
    fixed = set(re.findall(r"(?i)(?:do not|never|don't) (?:change|edit|modify) [`']?([\w./-]+\.py)", task + '\n' + spec))
    selected, editable = {}, {}
    query = task + '\n' + spec
    paths = [p for p in files if p.endswith(('.py', '.json'))]
    top = ranked(query, paths)[:3]
    query += ' ' + ' '.join(Path(p).stem for p in top)
    for name in ranked(query, paths):
        code = files[name]
        if not code.strip() or sum(map(len, selected.values())) + len(code) > 9600:
            continue
        selected[name] = code
        if (name.endswith('.py') and not is_test(name) and not {'test', 'tests'} & set(Path(name).parts)
                and name not in fixed and Path(name).name not in fixed):
            editable[name] = code
    if not editable:
        raise ValueError('no editable Python module fits')
    prefix = f'Request: {task}\nProject notes:\n{spec}\nOriginal files:\n'
    prefix += ''.join(f'\n# {name}\n{code}\n' for name, code in selected.items())
    return prefix, editable, {f'p{i}': s for i, s in enumerate(requirements, 1)}


def targets(files, without):
    spans = {}
    for path, code in files.items():
        spans[path] = (path, 0, len(code.splitlines()))
        if without != 'blocks':
            try:
                body = ast.parse(code).body
            except SyntaxError:
                continue
            for node in body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    start = min([node.lineno] + [n.lineno for n in node.decorator_list])
                    spans[path + ':' + node.name] = (path, start - 1, node.end_lineno)
    return spans


def single_target(files, task, without):
    if without in ('blocks', 'quick'):
        return None
    named = [p for p in files if p in task or Path(p).name in task]
    paths = named or list(files)
    if len(paths) != 1:
        return None
    path = paths[0]
    names = [name for name in targets({path: files[path]}, without) if name != path]
    matches = [name for name in names if name.split(':')[-1] in re.findall(r'\w+', task)]
    choices = matches or names
    return choices[0] if len(choices) == 1 else None


def python_text(text):
    lines = text.strip('\n').splitlines()
    if lines and lines[0].strip() in ('```', '```python', '```py') and lines[-1].strip() == '```':
        lines = lines[1:-1]
    return textwrap.dedent('\n'.join(lines)).rstrip() + '\n'


def replace(files, spans, reply):
    path, start, end = spans[reply['target']]
    lines = files[path].splitlines(keepends=True)
    replacement = python_text(reply['code'])
    if path != reply['target']:
        nodes = ast.parse(replacement).body
        if len(nodes) != 1 or getattr(nodes[0], 'name', None) != reply['target'].split(':')[-1]:
            raise ValueError('return just the named definition')
    lines[start:end] = [replacement]
    code = ''.join(lines)
    compile(code, path, 'exec')
    if code == files[path]:
        raise ValueError('no change')
    return {**files, path: code}


def publish(root, original, changes):
    if snapshot(root) != original:
        raise ValueError('project changed during the run')
    def save(path, text):
        # A failed write must not leave a truncated file.
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            try:
                out.write(text.encode())
                out.close()
                tmp.chmod(path.stat().st_mode & 0o777)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)

    written = []
    try:
        for name, text in changes.items():
            path = root / name
            save(path, text)
            written.append(path)
    except BaseException:
        for path in written:
            save(path, original[path.relative_to(root).as_posix()])
        raise


def request(url, body, seconds):
    dest = urlsplit(url)
    if (dest.scheme != 'http' or dest.hostname not in ('127.0.0.1', '::1', 'localhost')
            or dest.username is not None or dest.query or dest.fragment):
        raise ValueError('use an HTTP loopback address')
    host = '127.0.0.1' if dest.hostname == 'localhost' else dest.hostname
    link = http.client.HTTPConnection(host, dest.port, timeout=seconds)
    try:
        link.request('POST', dest.path.rstrip('/') + '/chat/completions',
                     json.dumps(body), {'Content-Type': 'application/json'})
        response = link.getresponse()
        raw = response.read(1_000_000).decode(errors='replace')
        if response.status != 200:
            error = OSError(f'local server returned HTTP {response.status}')
            error.reply = raw
            raise error
        return json.loads(raw)
    finally:
        link.close()


def ask(send, prompt, fields, limit, without, record=None):
    schema = dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
    body = dict(messages=[dict(role='user', content=prompt)], max_tokens=limit,
                cache_prompt=without != 'cache')
    if without != 'short':
        body['chat_template_kwargs'] = dict(enable_thinking=False)
    if without != 'grammar':
        body['response_format'] = dict(type='json_schema', json_schema=dict(name='change', strict=True, schema=schema))
    answer = send(body)
    if record is not None:
        record['reply'] = answer
    choice = answer['choices'][0]
    if not isinstance(choice, dict) or choice.get('finish_reason') != 'stop':
        raise ValueError('incomplete answer')
    result = json.loads(choice['message']['content'])
    if record is not None and isinstance(result, dict) and 'target' in result:
        record['target'] = result['target']
    if not isinstance(result, dict) or result.keys() != fields.keys() or any(
            not isinstance(v, str) or v not in fields[k].get('enum', [v]) for k, v in result.items()):
        raise ValueError('wrong reply fields')
    return result


# The parent supplies all test names and checks. A crashed child cannot report a pass.
CHECK = """
import contextlib, io, json, sys, unittest
sys.path.insert(0, '.')
names, probes = json.load(sys.stdin)
results = {}
class Record(unittest.TestResult):
    def startTest(self, test):
        super().startTest(test)
        results[str(test)] = 'did not finish'
    def addSuccess(self, test):
        results[str(test)] = ''
    def addSkip(self, test, why):
        results[str(test)] = 'skipped'
    def addExpectedFailure(self, test, err):
        results[str(test)] = 'expected failure'
    def addUnexpectedSuccess(self, test):
        results[str(test)] = 'unexpected success'

with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    record = Record()
    for path in names:
        count = record.testsRun
        suite = unittest.defaultTestLoader.loadTestsFromName(path[:-3].replace('/', '.'))
        suite.run(record)
        if count == record.testsRun:
            raise ValueError("no unittest cases in " + path)
    for test, detail in record.errors + record.failures:
        results[str(test)] = detail.strip().splitlines()[-1][:200]
    for key, code in probes.items():
        try:
            exec(compile(code, key, 'exec'), {})
        except Exception as error:
            where = error.__traceback__.tb_next
            line = where.tb_lineno if where else 1
            note = str(error) or code.splitlines()[line - 1]
            results[key] = f'{type(error).__name__} at line {line}: {note[:160]}'
        else:
            results[key] = ''
print(json.dumps(results))
"""


def child(root, script, data, seconds):
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen([sys.executable, '-ISB', '-c', script], cwd=root,
                                env={'HOME': str(root), 'LC_ALL': 'C'}, start_new_session=True,
                                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL)
        try:
            proc.communicate(json.dumps(data).encode(), timeout=seconds)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        if proc.returncode:
            raise ValueError('test process failed')
        out.seek(0)
        return out.read(65536)


def check(files, probes, seconds, run=child, *, old=True):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        for path, text in files.items():
            p = root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())
        data = [sorted(p for p in files if is_test(p)) if old else [], probes]
        result = json.loads(run(root, CHECK, data, min(seconds, 6)))
        if (not isinstance(result, dict) or not probes.keys() <= result.keys()
                or (not old and probes.keys() != result.keys())
                or not all(isinstance(value, str) for value in result.values())):
            raise ValueError('incomplete test result')
        return {key: value.replace(str(root.resolve()) + '/', '') for key, value in result.items()}


def private_log(folder):
    with tempfile.NamedTemporaryFile(dir=folder, prefix='replies-', suffix='.jsonl', delete=False) as out:
        return Path(out.name)


def log_attempt(trace, record):
    if trace:
        line = json.dumps(record)
        line = re.sub(r'/(?:Users|home)/[^/\\\s"]+', '/[home]', line)
        line = re.sub(r'(?<![\w.+-])[\w.+-]+@[\w.-]+\.\w+', '[email]', line)
        with trace.open('a') as out:
            out.write(line + '\n')


def call_timeout(left, seconds, without):
    # Leave a quarter of the clock for edits made without the generated checks.
    reserve = seconds / 4
    if without != 'plain' and left > reserve + 1:
        return left - reserve
    return max(.01, left)


def make_checks(send, prefix, group, error, without, record):
    record['target'] = list(group)
    prompt = (prefix + '\nWrite a short independent Python check for each item. Import from the '
              'project. Expose the reported bug with concrete inputs and a direct assert. '
              'Return JSON mapping each id to its Python code string. No fences.\n')
    prompt += '\n'.join(f'{k}: {v}' for k, v in group.items())
    if error and without != 'feedback':
        prompt += '\nFirst failure: ' + error
    reply = ask(send, prompt + f"\nTry {record['call']}.", dict.fromkeys(group, TEXT),
                100 + 220 * len(group), without, record)
    checks = {k: python_text(v) for k, v in reply.items()}
    for key, code in checks.items():
        compile(code, key, 'exec')
        if not any(isinstance(n, ast.Assert) and not isinstance(n.test, ast.Constant)
                   for n in ast.parse(code).body):
            raise ValueError(f'{key} needs a direct assert')
    return checks


def edit(send, prefix, sources, current, quick, focus, probes, error, without, record):
    spans = targets(current, without)
    phase = record['phase']
    if phase == 'quick':
        spans = {quick: spans[quick]}
        path, start, stop = spans[quick]
        block = ''.join(sources[path].splitlines(keepends=True)[start:stop])
        prompt = prefix.split('Original files:')[0] + f'# {path}\n{block}\nReturn the corrected definition.'
    else:
        prompt = prefix
        if phase != 'plain':
            if probes:
                prompt += '\nFixed checks:\n' + json.dumps(probes)
            if error and without != 'feedback':
                prompt += '\nFirst failure: ' + error
        if focus:
            spans = {k: v for k, v in spans.items() if v[0] == focus}
        prompt += ''.join(f'\nNow {p}:\n{text}' for p, text in current.items() if text != sources[p])
        prompt += (f"\nAttempt {record['call']}. Replace one whole top-level definition or module. "
                   'Keep imports and callers working.')
    prompt += '\nReturn JSON with target and code. No fences. Targets: ' + ', '.join(spans)
    record['offered'] = list(spans)
    fields = dict(target=dict(type='string', enum=list(spans)), code=TEXT)
    reply = ask(send, prompt, fields, 400 if phase == 'quick' else 1400, without, record)
    return replace(current, spans, reply)


def solve(root, task, send, seconds=400, calls=50, without=None, run=child, output=None, trace=None):
    if calls < 1:
        raise ValueError('no model calls available')
    end = time.monotonic() + seconds

    def remaining():
        left = end - time.monotonic()
        if left <= .25:
            raise TimeoutError('time limit')
        return left

    base = snapshot(root)
    prefix, sources, needs = context(base, task, without)
    quick = single_target(sources, task, without) if len(needs) == 1 else None
    old = check(base, {}, remaining(), run)
    keep = {k for k, v in old.items() if v in ('skipped', 'expected failure')}
    required = (old.keys() - keep) | needs.keys()
    probes, log = {}, []
    passed = {k for k, v in old.items() if not v}
    current, best = sources, None
    error = check_error = ''
    stalls = bad_checks = samples = 0
    paths, focus = list(sources), None
    last_path = paths[0]
    plain_started = False

    def first(result):
        return next((f'{k}: {v}'[:240] for k, v in result.items() if v and k not in keep), '')

    def verify(candidate, tests):
        return check({**base, **candidate}, tests, remaining(), run, old=False) if tests else {}

    for index in range(calls):
        left = end - time.monotonic()
        if left <= .25:
            break
        pending = [k for k in needs if k not in probes]
        plain = without != 'plain' and (left <= seconds / 4 + 1 or index == calls - 1)
        if quick and not index:
            phase = 'quick'
        elif pending and bad_checks < 2 and (not plain or (quick and index == 1 and best)):
            phase = 'checks'
        else:
            phase = 'plain' if plain else 'edit'
        record = dict(call=index + 1, phase=phase, target=phase, reply=None)
        reason = ''
        improved = False
        try:
            if phase == 'checks':
                group = {k: needs[k] for k in pending[:1 if bad_checks else 3]}
                tests = {**probes, **make_checks(send, prefix, group, check_error, without, record)}
                original = {**old, **verify(sources, tests)}
                if tests.keys() == needs.keys() and not first(original):
                    raise ValueError('no check exposed a problem on the original')
                checked = verify(best, tests) if best else original
                probes = tests
                passed = (old.keys() - keep if best else set()) | {k for k, v in checked.items() if not v}
                error = first(checked)
                check_error, bad_checks = '', 0
                reason = error or 'checks accepted'
            else:
                bad_checks = 0
                if phase == 'plain' and not plain_started:
                    current = best if best and passed != required else sources
                    focus, error, plain_started = None, '', True
                path, focus = focus, None
                candidate = edit(send, prefix, sources, current, quick, path, probes, error, without, record)
                if candidate == sources:
                    raise ValueError('back to the original')
                result = check({**base, **candidate}, {}, remaining(), run)
                for key in dict.fromkeys([*old, *result]):
                    expected = old[key] if key in keep else ''
                    if key not in old or result.get(key) not in ('', expected):
                        raise ValueError(key + ': ' + result.get(key, 'missing test'))
                # Even a probe that crashes its process must not lose the only safe edit.
                if best is None:
                    best, passed, improved = candidate, old.keys() - keep, True
                checked = verify(candidate, probes)
                good = (old.keys() - keep) | {k for k, v in checked.items() if not v}
                current, error = candidate, first(checked)
                reason = error or ('missing checks' if pending else 'passed')
                if (best is candidate or len(good) > len(passed) or
                        (len(good) == len(passed) and cost(sources, candidate) < cost(sources, best))):
                    best, passed, improved = candidate, good, True
        except (ValueError, KeyError, TypeError, IndexError, SyntaxError, RuntimeError, OverflowError,
                OSError, http.client.HTTPException, subprocess.TimeoutExpired) as exc:
            if record['reply'] is None:
                record['reply'] = getattr(exc, 'reply', getattr(exc, 'doc', None))
            reason = f'{type(exc).__name__}: {exc}'[:200]
            if isinstance(exc, subprocess.TimeoutExpired):
                reason = 'test process timed out'
            if phase == 'checks':
                bad_checks += 1
                check_error = reason
            else:
                error = reason
        log_attempt(trace, dict(record, reason=reason))
        target = record['target']
        log.append((target if isinstance(target, str) else phase, len(passed), reason))
        if best and passed == required and (improved or phase == 'checks' or reason == 'passed'):
            samples += 1
            if quick or without == 'sample' or samples == 2:
                break
            current, stalls = sources, 0
            error = 'Try an independent, smaller fix from the original files.'
        elif phase != 'checks':
            if isinstance(target, str) and target.split(':')[0] in sources:
                last_path = target.split(':')[0]
            stalls = 0 if improved else stalls + 1
            if stalls >= 2 and without != 'restart':
                focus = paths[(paths.index(last_path) + 1) % len(paths)]
                last_path = focus
                current, error, stalls = sources, '', 0
                log.append(('', len(passed), 'restart'))

    changes = {p: text for p, text in (best or {}).items() if sources[p] != text}
    complete = bool(changes) and passed == required
    saved = None
    if complete:
        publish(root, base, changes)
    elif changes:
        with tempfile.NamedTemporaryFile('w', dir=output or root.resolve().parent, prefix='not-proven-',
                                         suffix='.json', delete=False) as out:
            json.dump(changes, out, indent=2)
            saved = out.name
    return dict(complete=complete, saved=saved, changed=sorted(changes) if complete else [],
                passed=sorted(passed), missing=sorted(required - passed), skipped=sorted(keep),
                requirements=needs, attempts=log)


def cost(original, candidate):
    return sum(1 for path, value in candidate.items() if value != original[path]
               for line in difflib.ndiff(original[path].splitlines(), value.splitlines()) if line[0] in '+-')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task')
    parser.add_argument('--url', default='http://127.0.0.1:8080/v1')
    parser.add_argument('--model', default='local')
    parser.add_argument('--seconds', default=400, type=int)
    parser.add_argument('--without', choices=PARTS)
    parser.add_argument('--trust-code', required=True, action='store_true',
                        help='run generated Python with your rights. Use an isolated host.')
    args = parser.parse_args()
    end = time.monotonic() + args.seconds

    def send(body):
        left = call_timeout(end - time.monotonic(), args.seconds, args.without)
        return request(args.url, dict(body, model=args.model), left)

    try:
        trace = private_log(Path.cwd().resolve().parent)
        print('Private replies in', trace)
        result = solve(Path.cwd(), args.task, send, args.seconds, without=args.without, trace=trace)
    except (OSError, ValueError, SyntaxError, RuntimeError, http.client.HTTPException,
            KeyError, IndexError, TypeError, subprocess.TimeoutExpired) as exc:
        print('Stopped:', str(exc)[:200])
        return 1
    print('Changed ' + ', '.join(result['changed']) if result['complete'] else 'Incomplete. No edits applied.')
    if result['saved']:
        print('not proven. Saved candidate in', result['saved'])
    for key, need in result['requirements'].items():
        print('Passed' if key in result['passed'] else 'Open', key, need)
    for group in ('passed', 'missing', 'skipped'):
        print(group, ', '.join(result[group]) or 'none')
    if not result['complete']:
        print(next((s for _, _, s in reversed(result['attempts']) if s and s != 'restart'), 'No fix'))
    return int(not result['complete'])


if __name__ == '__main__':
    sys.exit(main())

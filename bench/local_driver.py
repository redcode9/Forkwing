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
import time
from urllib.parse import urlsplit

PARTS = ('focus', 'split', 'blocks', 'grammar', 'cache', 'short', 'feedback', 'restart', 'sample')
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
            for node in ast.parse(code).body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    start = min([node.lineno] + [n.lineno for n in node.decorator_list])
                    spans[path + ':' + node.name] = (path, start - 1, node.end_lineno)
    return spans


def replace(files, spans, reply):
    path, start, end = spans[reply['target']]
    lines = files[path].splitlines(keepends=True)
    lines[start:end] = [reply['code'].rstrip() + '\n']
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
        if response.status != 200:
            raise OSError(f'local server returned HTTP {response.status}')
        return json.loads(response.read(1_000_000))
    finally:
        link.close()


def ask(send, prompt, fields, limit, without):
    schema = dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
    body = dict(messages=[dict(role='user', content=prompt)], max_tokens=limit,
                cache_prompt=without != 'cache')
    if without != 'short':
        body['chat_template_kwargs'] = dict(enable_thinking=False)
    if without != 'grammar':
        body['response_format'] = dict(type='json_schema', json_schema=dict(name='change', strict=True, schema=schema))
    choice = send(body)['choices'][0]
    if not isinstance(choice, dict) or choice.get('finish_reason') != 'stop':
        raise ValueError('incomplete answer')
    result = json.loads(choice['message']['content'])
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


def check(files, probes, seconds, run=child):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        for path, text in files.items():
            p = root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())
        data = [sorted(p for p in files if is_test(p)), probes]
        result = json.loads(run(root, CHECK, data, min(seconds, 6)))
        if (not isinstance(result, dict) or not probes.keys() <= result.keys()
                or not all(isinstance(value, str) for value in result.values())):
            raise ValueError('incomplete test result')
        return {key: value.replace(str(root.resolve()) + '/', '') for key, value in result.items()}


def solve(root, task, send, seconds=400, calls=50, without=None, run=child, output=None):
    if calls < 1:
        raise ValueError('no model calls available')
    end = time.monotonic() + seconds
    base = snapshot(root)
    prefix, sources, needs = context(base, task, without)
    prompt = prefix + '\nWrite one short independent Python check per requirement, before any edit. ' \
        'Import from the project. Use concrete inputs and assert the expected result. ' \
        'Keep existing return types. Return JSON mapping each id to its Python code string.\n'
    prompt += '\n'.join(f'{k}: {v}' for k, v in needs.items())

    def remaining():
        left = end - time.monotonic()
        if left <= .25:
            raise TimeoutError('time limit')
        return left

    log = []
    for used in range(1, min(2, calls) + 1):
        remaining()
        try:
            probes = ask(send, prompt, dict.fromkeys(needs, TEXT), min(2400, 300 + 220 * len(needs)), without)
            for key, code in probes.items():
                if not any(isinstance(n, ast.Assert) and not isinstance(n.test, ast.Constant)
                           for n in ast.parse(code).body):
                    raise ValueError(f'{key} needs a direct assert')
            break
        except (ValueError, KeyError, TypeError, IndexError, SyntaxError) as exc:
            if used == min(2, calls):
                raise
            log.append(('checks', 0, str(exc)[:150]))
            prompt += '\nTry again. Each value needs valid Python with a direct assert.'
    before = check(base, probes, remaining(), run)
    keep = {k for k, v in before.items() if k not in probes and v in ('skipped', 'expected failure')}
    required = before.keys() - keep
    if all(not before[k] for k in required):
        raise ValueError('no check exposed a problem')
    prefix += '\nFixed checks:\n' + json.dumps(probes) + '\n'
    best, passed = sources, {k for k in required if not before[k]}
    # Rank real edits against each other, even if a bad probe fails on every edit.
    current, score = best, -1
    error = next(k + ': ' + v for k, v in before.items() if k in required and v)
    stalls = samples = 0
    for attempt in range(used, calls):
        try:
            remaining()
            spans = targets(current, without)
            delta = ''.join(f'\nNow {p}:\n{text}' for p, text in current.items() if text != sources[p])
            fields = dict(target=dict(type='string', enum=list(spans)), code=TEXT)
            hint = '' if without == 'feedback' or not error else '\nFirst failure: ' + error
            question = (prefix + delta + hint + f'\nAttempt {attempt}. Fix one cause. Return JSON with target and code. '
                        'Replace one whole module or one whole top-level definition. Keep imports and callers working. '
                        'Code is a string, without fences. Targets: ' + ', '.join(spans))
            reply = ask(send, question, fields, 1400, without)
            candidate = replace(current, spans, reply)
            result = check({**base, **candidate}, probes, remaining(), run)
            failures = [k for k in before if k in required and result.get(k) != '']
            regression = sorted(k for k in before.keys() - probes.keys()
                                if result.get(k) != '' and (k not in keep or result.get(k) != before[k]))
            regression += sorted(result.keys() - before.keys())
            good = required - set(failures)
            first = (regression or failures or [''])[0]
            error = (first + ': ' + result.get(first, 'missing test'))[:240] if first else ''
            log.append((reply['target'], len(good), error))
            if not regression:
                current = candidate
                if candidate != sources and (len(good) > score or (
                        len(good) == score and cost(sources, candidate) < cost(sources, best))):
                    best, passed, score = candidate, good, len(good)
                    stalls = -1
            if not regression and not failures and candidate != sources:
                samples += 1
                if without == 'sample' or samples == 2:
                    break
                current, stalls = sources, -1
                error = 'Try an independent, smaller fix from the original files.'
        except (OSError, http.client.HTTPException, subprocess.TimeoutExpired) as exc:
            log.append(('', 0, type(exc).__name__))
            break
        except (ValueError, KeyError, TypeError, IndexError, SyntaxError, RuntimeError) as exc:
            error = str(exc)[:200]
            log.append(('', 0, error))
        stalls += 1
        if stalls >= 2 and without != 'restart':
            if samples:
                break
            current, error, stalls = sources, '', 0
            log.append(('', len(passed), 'restart'))
    changes = {p: text for p, text in best.items() if sources[p] != text}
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
        return request(args.url, dict(body, model=args.model), max(.01, end - time.monotonic()))

    try:
        result = solve(Path.cwd(), args.task, send, args.seconds, without=args.without)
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

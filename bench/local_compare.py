"""One local model, two workflows, two rounds. Only the orchestrator starts this."""
import argparse
import contextlib
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

from bench import common_host, hosted_check, isolated, local_driver, local_tasks
from bench.runner import digest, write

CACHE = Path.home() / '.cache/forkwing-bench'
LOCAL = CACHE / 'local'
OUT = CACHE / 'data/next'
MODEL = 'Ornith-1.5-9B-Q4_K_M'
TASKS = ('slug', 'currency', 'delete', 'crash', 'vague', 'refunds', 'resume', 'workspaces')
SECONDS, CALLS, CONTEXT, ANSWER = 200, 50, 32768, 8192
TEMP = 1.0


def cases(holdout):
    if not holdout:
        return {task: hosted_check.load(task) for task in TASKS}
    data = json.loads(holdout.read_text())
    if not isinstance(data, dict) or len(data) != 8 or set(data).intersection(TASKS):
        raise ValueError('need eight new tasks')
    result = {}
    for task, row in data.items():
        files = {**row['base'], **row.get('dirty', {})}
        if (not task.isidentifier() or not row['prompt'] or not row['checks'] or not files
                or any(not re.fullmatch(r'[\w/-]+\.(?:py|json|md)', p) or p.startswith('/') for p in files)):
            raise ValueError('invalid fixture')
        result[task] = row['prompt'], row['base'], row.get('dirty', {}), row['checks']
    return result


def schedule(tasks):
    order = sorted(tasks)
    random.Random(2317).shuffle(order)
    for rep in (1, 2):
        for i, task in enumerate(order):
            ways = ('alone', 'driver')
            for way in ways if (i + rep) % 2 else reversed(ways):
                yield task, rep, way


def grade(rows, tasks=TASKS):
    matrix = {(r['task'], r['rep'], r['way']): r['solved'] for r in rows}
    if len(matrix) != len(rows) or not matrix.keys() <= set(schedule(tasks)):
        raise ValueError('duplicate or unknown run')
    if len(rows) != 32:
        return dict(counted=len(rows), left=32 - len(rows), keep=None)

    def scores(way):
        return {t: sum(matrix[t, r, way] for r in (1, 2)) for t in tasks}

    a, d = scores('alone'), scores('driver')
    alone, driver = sum(a.values()), sum(d.values())
    lost = [t for t in tasks if a[t] == 2 and d[t] < 2]
    win = (driver > alone and driver >= 2 * alone) or driver >= alone + 3
    return dict(alone=alone, driver=driver, lost=lost, keep=win and not lost)


def spare():
    line = subprocess.check_output(['memory_pressure'], timeout=5, text=True)
    return int(line.split('percentage:')[1].strip().rstrip('%'))


def ready():
    return spare() >= 50 and os.getloadavg()[0] <= 25


def endpoint(port, path, method='GET'):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=4)
    try:
        conn.request(method, path)
        return conn.getresponse().status == 200
    finally:
        conn.close()


def check_server(port):
    """Make sure this server honors the schema before either method starts."""
    def send(body):
        return local_driver.request(f'http://127.0.0.1:{port}/v1', dict(body, model='local'), 30)

    fields = dict(probe=dict(type='string', enum=['ready']))
    local_driver.ask(send, 'Reply with the number 1.', fields, 64, None)


@contextlib.contextmanager
def engine(binary, weights, deadline):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as folder:
        command = [str(binary), '-m', str(weights), '--alias', 'local', '--port', str(port),
                   '--host', '127.0.0.1', '--offline', '--no-webui', '--jinja', '--slots',
                   '-c', str(CONTEXT), '-ngl', '99', '-np', '1', '--slot-save-path', folder, '--cache-ram', '0']
        proc = subprocess.Popen(command, cwd=folder, env=dict(HOME=folder, TMPDIR=folder, PATH='/usr/bin:/bin'),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stop = threading.Event()

        def watch():
            while not stop.wait(2):
                try:
                    if time.monotonic() < deadline and spare() >= 15:
                        continue
                except (OSError, ValueError, IndexError, subprocess.SubprocessError):
                    pass
                proc.terminate()
                return

        guard = threading.Thread(target=watch, daemon=True)
        guard.start()
        try:
            limit = time.monotonic() + 150
            while time.monotonic() < limit:
                if proc.poll() is not None:
                    break
                alive = False
                with contextlib.suppress(OSError, http.client.HTTPException):
                    alive = endpoint(port, '/health')
                if alive:
                    yield port, proc
                    return
                time.sleep(1)
            raise RuntimeError('local model did not start or memory guard stopped it')
        finally:
            stop.set()
            guard.join(6)
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def plain(port, seed, prompt, files):
    def prepare(project):
        (project.parent / 'bin/python3').symlink_to(sys.executable)

    return common_host.run('A', prompt, files=files, sources={}, binary=LOCAL / 'bin/opencode/package/bin/opencode',
                           rg=LOCAL / 'bin/rg/rg', host_deps=LOCAL / 'bin/hostdeps', init_git=False,
                           model=dict(limit=dict(context=CONTEXT, output=ANSWER)), customize=prepare,
                           forward=local_tasks.forward(port, seed, ANSWER, TEMP),
                           limit=CALLS, timeout=SECONDS, inspect=hosted_check.sources)


def direct(port, seed, prompt, files, without):
    calls, detail = [], {}
    url = f'http://127.0.0.1:{port}/v1'
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        write(root, files)
        start = time.monotonic()

        def send(body):
            left = SECONDS - (time.monotonic() - start) - .5
            if left < .25 or len(calls) >= CALLS:
                raise TimeoutError('budget')
            call = dict(request=True)
            calls.append(call)
            fixed = dict(body, model='local', seed=seed, temperature=TEMP, timings_per_token=True,
                         **local_tasks.SAMPLING)
            answer = local_driver.request(url, fixed, left)
            call.update(status=200, body=json.dumps(answer).encode())
            return answer

        try:
            result = local_driver.solve(root, prompt, send, SECONDS - .5, CALLS, without, isolated.child)
            code = 0 if result['complete'] else 1
            detail = dict(passed=result['passed'], missing=result['missing'], skipped=result['skipped'],
                          attempts=[(path, score, reason.split(':')[0][:60]) for path, score, reason in result['attempts']])
        except (OSError, ValueError, SyntaxError, KeyError, TypeError, IndexError, RuntimeError,
                http.client.HTTPException, subprocess.TimeoutExpired) as exc:
            code = type(exc).__name__
        elapsed = time.monotonic() - start
        return dict(exit='timeout' if elapsed > SECONDS else code, seconds=round(elapsed, 2),
                    calls=calls, leftovers=0, result=hosted_check.sources(root), detail=detail)


def trial(port, task, rep, way, case, without, proc):
    prompt, base, dirty, checks = case
    files = {**base, **dirty}
    seed = int(hashlib.sha256(f'{task}:{rep}'.encode()).hexdigest()[:8], 16) % 2**31
    if not endpoint(port, '/slots/0?action=erase', 'POST'):
        raise RuntimeError('could not empty the prompt cache')
    row = plain(port, seed, prompt, files) if way == 'alone' else direct(port, seed, prompt, files, without)
    if proc.poll() is not None:
        return None
    # No hidden check is in the working tree or sent to either method.
    result = row['result']
    result.pop('opencode.json', None)
    failed = hosted_check.failures(result, checks)
    if row['seconds'] > SECONDS:
        row['exit'] = 'timeout'
    if not row['calls'] and row['exit'] == 0:
        row['exit'] = 'no calls'
    return dict(task=task, rep=rep, way=way, seed=seed, diff=digest(result), detail=row.get('detail'),
                **local_tasks.summary(row, failed, checks))


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def confirm(tasks, models):
    """Keep both confirmation models on the same unseen tasks and driver."""
    development = OUT / 'development' / MODEL / 'full'
    rows = [json.loads(p.read_text()) for p in development.glob('run-*.json')]
    if not grade(rows)['keep']:
        raise ValueError('confirmation requires a development win')
    original = json.loads((development / 'plan.json').read_text())
    if original['code'][1] != file_hash(Path(local_driver.__file__)):
        raise ValueError('driver changed since development')
    plan = OUT / 'holdout' / 'pair.json'
    pair = dict(models=sorted(models), fixtures=digest(tasks))
    if plan.exists():
        if json.loads(plan.read_text()) != pair:
            raise ValueError('confirmation tasks or models changed')
    else:
        plan.write_text(json.dumps(pair, indent=2))


def freeze(folder, plan):
    path = folder / 'plan.json'
    if path.exists():
        if json.loads(path.read_text()) != plan:
            raise ValueError('plan changed, cannot mix runs')
    else:
        path.write_text(json.dumps(plan, indent=2))
    marker = folder / 'active.json'
    if marker.exists():
        try:
            row = json.loads(marker.read_text())
        except ValueError:
            row = {}
        if 'solved' in row:
            key = row['task'], row['rep'], row['way']
            i = list(schedule(plan['tasks'])).index(key)
            marker.replace(folder / f'run-{i:02}.json')
        else:
            marker.rename(folder / f'interrupted-{time.time_ns()}.json')
    rows = [json.loads(p.read_text()) for p in sorted(folder.glob('run-*.json'))]
    grade(rows, plan['tasks'])
    return rows


def compare(folder, tasks, without, binary, weights, deadline):
    plan = dict(tasks=sorted(tasks), fixtures=digest(tasks), model=weights.name, weights=file_hash(weights),
                server=file_hash(binary), host=file_hash(LOCAL / 'bin/opencode/package/bin/opencode'),
                without=without, seconds=SECONDS, calls=CALLS, answer=ANSWER, context=CONTEXT,
                temperature=TEMP, sampling=local_tasks.SAMPLING, python=sys.version.split()[0],
                code=[file_hash(Path(module)) for module in
                      (__file__, local_driver.__file__, common_host.__file__, local_tasks.__file__,
                       hosted_check.__file__, isolated.__file__)])
    rows = freeze(folder, plan)
    done = {(r['task'], r['rep'], r['way']) for r in rows}
    if len(done) == 32:
        return rows
    if not ready():
        raise RuntimeError('low memory or high load. Resume later')
    if isolated.evaluate({'test.py': ''}, {}, 'assert True') != 'passed':
        raise RuntimeError('scorer unavailable')
    with engine(binary, weights, deadline) as (port, proc):
        check_server(port)
        for i, key in enumerate(schedule(tasks)):
            if key in done:
                continue
            if time.monotonic() + SECONDS + 30 >= deadline:
                break
            task, rep, way = key
            print(task, rep, way, flush=True)
            entry = dict(task=task, rep=rep, way=way)
            marker = folder / 'active.json'
            marker.write_text(json.dumps(entry))
            row = trial(port, task, rep, way, tasks[task], without, proc)
            if row is None:
                marker.rename(folder / f'interrupted-{time.time_ns()}.json')
                print('server stopped. Resume this run later')
                break
            marker.write_text(json.dumps(row))
            marker.replace(folder / f'run-{i:02}.json')
            rows.append(row)
            print(json.dumps(row), flush=True)
            if not row['calls'] or row['uncounted'] == row['calls']:
                print('No measured call. Failure saved. Check the server before resuming.')
                break
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--without', choices=local_driver.PARTS)
    parser.add_argument('--holdout', type=Path)
    parser.add_argument('--model', default=MODEL, help='local GGUF stem')
    parser.add_argument('--partner', help='other model for the same eight new tasks')
    parser.add_argument('--server', type=Path, help='llama-server in the local tools folder')
    args = parser.parse_args()
    if sys.platform != 'darwin' or not re.fullmatch(r'[\w][\w.-]*', args.model):
        parser.error('the comparison needs macOS and a local model name')
    if not args.holdout and args.model != MODEL:
        parser.error('development uses Ornith only')
    if args.holdout and (args.partner == args.model or not re.fullmatch(r'[\w][\w.-]*', args.partner or '')):
        parser.error('name the second confirmation model with --partner')
    tasks = cases(args.holdout)
    folder = OUT / ('holdout' if args.holdout else 'development') / args.model / (args.without or 'full')
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    deadline = time.monotonic() + 7170
    with (OUT / 'model.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.holdout:
            confirm(tasks, (args.model, args.partner))
        if not ready():
            raise SystemExit('low memory or high load. Resume later')
        binaries = [args.server] if args.server else sorted({p.resolve() for p in LOCAL.rglob('llama-server')
                                                             if p.is_file() and os.access(p, os.X_OK)})
        if len(binaries) > 1:
            binaries = [p for p in binaries if '13747' in str(p)]
        if len(binaries) != 1 or LOCAL.resolve() not in binaries[0].resolve().parents:
            parser.error('specify one local --server')
        weights = LOCAL / 'models' / (args.model + '.gguf')
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
        signal.signal(signal.SIGALRM, lambda *_: sys.exit('two hours reached, resume later'))
        signal.alarm(7190)
        rows = compare(folder, tasks, args.without, binaries[0].resolve(), weights, deadline)
        signal.alarm(0)
        print(json.dumps(grade(rows, tasks)))


if __name__ == '__main__':
    main()

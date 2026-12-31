"""One local model, three workflows, two rounds. Only the orchestrator starts this."""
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
SERIES = 'local-dev-2'
MODEL = 'Ornith-1.5-9B-Q4_K_M'
TASKS = ('slug', 'currency', 'delete', 'crash', 'vague', 'refunds', 'resume', 'workspaces')
WAYS = ('alone', 'off', 'driver')
SECONDS, CALLS, CONTEXT, ANSWER = 400, 50, 32768, 8192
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
            start = (i + rep - 1) % len(WAYS)
            for way in WAYS[start:] + WAYS[:start]:
                yield task, rep, way


def grade(rows, tasks=TASKS):
    matrix = {(r['task'], r['rep'], r['way']): r['solved'] for r in rows}
    jobs = set(schedule(tasks))
    if (len(matrix) != len(rows) or not matrix.keys() <= jobs
            or any(type(value) is not bool for value in matrix.values())):
        raise ValueError('duplicate or unknown run')
    if len(rows) != len(jobs):
        return dict(counted=len(rows), left=len(jobs) - len(rows), keep=None, ship_off=None)

    scores = {w: {t: sum(matrix[t, r, w] for r in (1, 2)) for t in tasks} for w in WAYS}
    totals = {w: sum(score.values()) for w, score in scores.items()}
    best = [w for w in ('alone', 'off') if totals[w] == max(totals['alone'], totals['off'])]

    def verdict(way, baselines):
        lost = sorted(t for t in tasks if scores[way][t] < 2 and any(scores[w][t] == 2 for w in baselines))
        target, actual = totals[baselines[0]], totals[way]
        win = actual > target and (actual >= 2 * target or actual >= target + 3)
        return win and not lost, lost

    keep, lost = verdict('driver', best)
    ship, off_lost = verdict('off', ['alone'])
    return dict(**totals, baseline=best, lost=lost, keep=keep, off_lost=off_lost, ship_off=ship)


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
    """Reject a template that ignores the switch or already defaults to off."""
    def render(**options):
        body = dict(messages=[dict(role='user', content='Hello')], **options)
        status, _, data = local_tasks.ask(port, 'POST', '/apply-template', json.dumps(body))
        if status != 200:
            raise RuntimeError('cannot check the thinking switch')
        return json.loads(data)['prompt']

    if render() == render(chat_template_kwargs=dict(enable_thinking=False)):
        raise RuntimeError('thinking off did not change the default prompt')

    def send(body):
        return local_driver.request(f'http://127.0.0.1:{port}/v1', dict(body, model='local'), 30)

    fields = dict(probe=dict(type='string', enum=['ready']))
    local_driver.ask(send, 'Reply with the number 1.', fields, 64, None)


def rehearse(port, folder):
    """Record a short, unscored task and replay the actual replies without the server."""
    trace = local_driver.private_log(folder)

    def send(body):
        fixed = dict(body, model='local', seed=2317, temperature=TEMP, **local_tasks.SAMPLING)
        return local_driver.request(f'http://127.0.0.1:{port}/v1', fixed, 15)

    def exercise(reply, log=None):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'project'
            write(root, {'scale.py': 'def triple(n): return n + 3\n'})
            result = local_driver.solve(root, 'Fix triple in scale.py. Multiply the input by three.',
                                        reply, calls=3, run=isolated.child, trace=log)
            saved = Path(result['saved']).read_text() if result['saved'] else None
            return (result['complete'], result['passed'], result['missing'], len(result['attempts']),
                    digest(hosted_check.sources(root)), saved)

    live = exercise(send, trace)
    records = [json.loads(line) for line in trace.read_text().splitlines()]
    if not any(r['reply'] is not None for r in records):
        raise RuntimeError('no model answer to replay')
    replies = [r['reply'] for r in records]
    replay = exercise(lambda body: replies.pop(0))
    if replies or replay != live:
        raise RuntimeError('recorded replies gave a different result')
    print('Unscored replay', trace.name, len(records), 'calls, complete', live[0], flush=True)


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


def plain(port, seed, prompt, files, thinking_off=False):
    def prepare(project):
        (project.parent / 'bin/python3').symlink_to(sys.executable)

    return common_host.run('A', prompt, files=files, sources={}, binary=LOCAL / 'bin/opencode/package/bin/opencode',
                           rg=LOCAL / 'bin/rg/rg', host_deps=LOCAL / 'bin/hostdeps', init_git=False,
                           model=dict(limit=dict(context=CONTEXT, output=ANSWER)), customize=prepare,
                           forward=local_tasks.forward(port, seed, ANSWER, TEMP, thinking_off=thinking_off),
                           limit=CALLS, timeout=SECONDS, inspect=hosted_check.sources)


def direct(port, seed, prompt, files, without, output):
    trace = local_driver.private_log(output)
    calls, detail = [], dict(trace=trace.name)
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
            timeout = local_driver.call_timeout(left, SECONDS - .5, without)
            answer = local_driver.request(url, fixed, timeout)
            # Driver replies have no host tools. Keep malformed choices out of the host parser.
            timing = answer.get('timings') if isinstance(answer, dict) else None
            if isinstance(timing, dict):
                counts = {k: timing.get(k) for k in ('prompt_n', 'predicted_n', 'prompt_ms', 'predicted_ms')}
                counts['cache_n'] = timing.get('cache_n', 0)
                if all(type(n) in (int, float) and 0 <= n < float('inf') for n in counts.values()):
                    call.update(status=200, body=json.dumps(dict(timings=counts)).encode())
            return answer

        try:
            result = local_driver.solve(root, prompt, send, SECONDS - .5, CALLS, without, isolated.child, output, trace)
            code = 0 if result['complete'] else 1
            detail.update(passed=result['passed'], missing=result['missing'], skipped=result['skipped'],
                          attempts=len(result['attempts']))
            if result['saved']:
                detail.update(status='not proven', saved=Path(result['saved']).name)
        except (OSError, ValueError, SyntaxError, KeyError, TypeError, IndexError, RuntimeError,
                http.client.HTTPException, subprocess.TimeoutExpired) as exc:
            code = type(exc).__name__
            local_driver.log_attempt(trace, dict(phase='stop', reason=f'{code}: {exc}'[:200]))
        elapsed = time.monotonic() - start
        return dict(exit='timeout' if elapsed > SECONDS else code, seconds=round(elapsed, 2),
                    calls=calls, leftovers=0, result=hosted_check.sources(root), detail=detail)


def trial(port, task, rep, way, case, without, proc, output=OUT):
    prompt, base, dirty, checks = case
    files = {**base, **dirty}
    seed = int(hashlib.sha256(f'{task}:{rep}'.encode()).hexdigest()[:8], 16) % 2**31
    if not endpoint(port, '/slots/0?action=erase', 'POST'):
        raise RuntimeError('could not empty the prompt cache')
    if way == 'driver':
        row = direct(port, seed, prompt, files, without, output)
    else:
        row = plain(port, seed, prompt, files, thinking_off=way == 'off')
    if proc.poll() is not None:
        return None
    # No hidden check is in the working tree or sent to any method.
    result = row['result']
    result.pop('opencode.json', None)
    failed = hosted_check.failures(result, checks)
    detail = row.get('detail') or {}
    if detail.get('saved'):
        changes = json.loads((output / detail['saved']).read_text())
        detail['candidate_failed'] = hosted_check.failures({**files, **changes}, checks)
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
    development = OUT / SERIES / 'development' / MODEL / 'full'
    if not (development / 'plan.json').exists():
        raise ValueError('confirmation requires a development win')
    original = json.loads((development / 'plan.json').read_text())
    if not grade(records(development, original))['keep']:
        raise ValueError('confirmation requires a development win')
    if original['code'][1] != file_hash(Path(local_driver.__file__)):
        raise ValueError('driver changed since development')
    plan = OUT / SERIES / 'holdout' / 'pair.json'
    pair = dict(models=sorted(models), fixtures=digest(tasks))
    if plan.exists():
        if json.loads(plan.read_text()) != pair:
            raise ValueError('confirmation tasks or models changed')
    else:
        plan.write_text(json.dumps(pair, indent=2))


def records(folder, plan):
    jobs = list(schedule(plan['tasks']))
    rows = []
    stamp = digest(plan)
    for path in sorted(folder.glob('run-*.json')):
        row = json.loads(path.read_text())
        if (row.get('plan') != stamp or path.name != f'run-{len(rows):02}.json'
                or len(rows) >= len(jobs) or (row['task'], row['rep'], row['way']) != jobs[len(rows)]):
            raise ValueError('wrong plan or run order, cannot mix runs')
        rows.append(row)
    grade(rows, plan['tasks'])
    return rows


def freeze(folder, plan):
    path = folder / 'plan.json'
    if path.exists():
        if json.loads(path.read_text()) != plan:
            raise ValueError('plan changed, cannot mix runs')
    elif any(folder.iterdir()):
        raise ValueError('records without a plan, cannot mix runs')
    else:
        path.write_text(json.dumps(plan, indent=2))
    rows = records(folder, plan)
    marker = folder / 'active.json'
    if marker.exists():
        try:
            row = json.loads(marker.read_text())
        except ValueError:
            row = {}
        if row and row.get('plan') != digest(plan):
            raise ValueError('active record from another plan, cannot mix runs')
        if 'solved' in row:
            key = row['task'], row['rep'], row['way']
            i = list(schedule(plan['tasks'])).index(key)
            if i != len(rows):
                raise ValueError('unexpected active run')
            grade(rows + [row], plan['tasks'])
            marker.replace(folder / f'run-{i:02}.json')
            rows.append(row)
        else:
            marker.rename(folder / f'interrupted-{time.time_ns()}.json')
    return rows


def compare(folder, tasks, without, binary, weights, deadline):
    plan = dict(series=SERIES, tasks=sorted(tasks), ways=list(WAYS), fixtures=digest(tasks),
                model=weights.name, weights=file_hash(weights),
                server=file_hash(binary), host=file_hash(LOCAL / 'bin/opencode/package/bin/opencode'),
                without=without, seconds=SECONDS, calls=CALLS, answer=ANSWER, context=CONTEXT,
                temperature=TEMP, sampling=local_tasks.SAMPLING, python=sys.version.split()[0],
                code=[file_hash(Path(module)) for module in
                      (__file__, local_driver.__file__, common_host.__file__, local_tasks.__file__,
                       hosted_check.__file__, isolated.__file__)])
    rows = freeze(folder, plan)
    done = {(r['task'], r['rep'], r['way']) for r in rows}
    if len(done) == len(tasks) * len(WAYS) * 2:
        return rows
    if not ready():
        raise RuntimeError('low memory or high load. Resume later')
    if isolated.evaluate({'test.py': ''}, {}, 'assert True') != 'passed':
        raise RuntimeError('scorer unavailable')
    with engine(binary, weights, deadline) as (port, proc):
        check_server(port)
        if not rows and not without and set(tasks) == set(TASKS):
            rehearse(port, folder)
        for i, key in enumerate(schedule(tasks)):
            if key in done:
                continue
            task, rep, way = key
            # The sandbox can spend ten seconds per check, twice with a saved candidate.
            if time.monotonic() + SECONDS + 30 + 20 * len(tasks[task][3]) >= deadline:
                break
            print(task, rep, way, flush=True)
            entry = dict(task=task, rep=rep, way=way, plan=digest(plan))
            marker = folder / 'active.json'
            marker.write_text(json.dumps(entry))
            row = trial(port, task, rep, way, tasks[task], without, proc, folder)
            if row is None:
                marker.rename(folder / f'interrupted-{time.time_ns()}.json')
                print('server stopped. Resume this run later')
                break
            row['plan'] = entry['plan']
            marker.write_text(json.dumps(row))
            marker.replace(folder / f'run-{i:02}.json')
            rows.append(row)
            print(json.dumps(row), flush=True)
            if not row['calls'] or row['uncounted'] == row['calls']:
                print('No measured call. Failure saved. Check the server before resuming.')
                break
    return rows


def main():
    deadline = time.monotonic() + 7170
    signal.signal(signal.SIGALRM, lambda *_: sys.exit('two hours reached, resume later'))
    signal.alarm(7180)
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
    folder = OUT / SERIES / ('holdout' if args.holdout else 'development') / args.model / (args.without or 'full')
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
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
        rows = compare(folder, tasks, args.without, binaries[0].resolve(), weights, deadline)
        signal.alarm(0)
        print(json.dumps(grade(rows, tasks)))


if __name__ == '__main__':
    main()

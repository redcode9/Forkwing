"""One local model server, Qwen3 4B or with --use ornith Ornith 9B. Repeat run with the same arguments to resume.

On a disposable root Colab T4, supply --server, --model and a --tools
directory containing the cloud pi, opencode, node and rg executables.
"""
import argparse
from contextlib import ExitStack, contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from bench import agent_host
from bench.cloud import failed_host, hosts, kernel, machine, relay

PLAN = dict(suite='relay-dev', model='small')
WAYS = (*relay.WAYS, 'relay-new')
LOCAL = agent_host.CACHE / 'local'
MODEL = machine.MODELS['small'][1][0][0]
SECONDS = dict(small=420, ornith=900)  # the limits of the earlier tests
MAC = sys.platform == 'darwin'
GIB = 2**30


def schedule(turn=1, model='small'):
    for i, task in enumerate(relay.tasks(PLAN)):
        for j, host in enumerate(('pi', 'opencode')):
            start = (2 * i + j) % 3
            yield [dict(host=host, task=task, way=way, seed=relay.seed(host, task) + turn - 1,
                        model=model, gpu=0, slot=0, rate=dict(seconds=SECONDS[model]), standin=False, without='')
                   for way in WAYS[start:] + WAYS[:start]]


def level():
    """Percent of memory that macOS still calls free."""
    return int(subprocess.check_output(['sysctl', '-n', 'kern.memorystatus_level'], timeout=5))


def available():
    if MAC:  # The owner allows us to go down to 2%.
        return (level() - 2) * os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') // 100
    ram = re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text())
    gpu = subprocess.check_output(['nvidia-smi', '-i', '0', '--query-gpu=memory.free',
                                   '--format=csv,noheader,nounits'], timeout=10)
    return min(int(ram[1]) * 1024, int(gpu) * 2**20)


def capacity(model, output):
    for folder in (output.parent, tempfile.gettempdir()):
        if shutil.disk_usage(folder).free < 5 * GIB:
            raise SystemExit(f'Need 5 GiB free on {folder}')
    # Qwen3-4B, 32K q8_0 KV cache (~2.4 GiB) plus compute buffers.
    need = model.stat().st_size + 3 * GIB
    free = available()
    if free < need:
        raise SystemExit(f'Need {need/GIB:.2f} GiB available for model and context, found {free/GIB:.2f}')


def check_tools(args):
    tools = args.tools
    node = tools / ('node/node_modules/.bin/node' if MAC else 'node')
    pi = tools / 'pi/node_modules/.bin/pi' if MAC else tools / 'pi'
    oc = tools / ('oc/opencode' if MAC else 'opencode')
    commands = dict(pi=[node, pi] if MAC else [pi], opencode=[oc], node=[node])
    paths = [node, pi, oc, args.server, args.model, args.rg]
    missing = [str(p) for p in paths if not p.is_file() or p != args.model and not os.access(p, os.X_OK)]
    if missing:
        raise SystemExit('Missing or not executable\n' + '\n'.join(missing))
    capacity(args.model, args.out)
    with tempfile.TemporaryDirectory() as home:
        env = dict(HOME=home, PATH=agent_host.SYSTEM, PI_OFFLINE='1',
                   OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_MODELS_FETCH='true')
        for name, cmd in commands.items():
            version = re.search(r'\d+\.\d+\.\d+', machine.TOOLS[name][0])[0]
            actual = subprocess.check_output([*cmd, '--version'], env=env, cwd=home, text=True, timeout=20)
            if not actual.strip() or actual.split()[-1].removeprefix('v') != version:
                raise SystemExit(f'Expected {name} {version}, found {actual.strip()}')
    with args.model.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != machine.MODELS[args.use][1][0][1]:
            raise SystemExit(f'Wrong model digest for {args.model}')
    if not MAC:
        os.environ['PATH'] = str(tools) + ':' + os.environ['PATH']
        hosts.configure(tools, False)  # Disposable root Colab kernel with preinstalled tools.


def scripts(path):
    if (path / 'skills/forkwing/scripts').is_dir():
        path = path / 'skills/forkwing/scripts'
    if path.name == 'local.py':
        path = path.parent
    if not (path / 'local.py').is_file():
        raise SystemExit(f'Missing {path / "local.py"}')
    return path.resolve()


def history(groups, rows, identity):
    """Keep attempts in order. Never splice a partial triple across servers."""
    done = []
    attempt, retries = [], 0
    for index, row in enumerate(rows):
        if len(done) == len(groups):
            raise ValueError('extra session')
        group = groups[len(done)]
        if row['way'] == group[0]['way']:
            retries += bool(attempt)
            attempt = []
        if len(attempt) == 3 or retries > 1:
            raise ValueError('unexpected retry')
        expected = group[len(attempt)]
        if (row['index'] != index or row['relays'] != identity
                or any(row[k] != v for k, v in expected.items())):
            raise ValueError('different schedule or relays')
        attempt.append(row)
        if len(attempt) == 3 and not any(map(failed_host, attempt)):
            done.append(attempt)
            attempt, retries = [], 0
    return done, retries + bool(attempt)


def report(rows, done):
    def totals(side):
        for key in ('seconds', 'read', 'written'):
            yield round(sum(r[key] for r in side), 3) if side and all(r.get(key) is not None for r in side) else '?'

    print('index host task way result exit broken seconds input written')
    for r in rows:
        result = 'interruption' if failed_host(r) else relay.reason(r) or 'solved'
        print(r['index'], r['host'], r['task'], r['way'], result, r['exit'],
              '?' if r['broken'] is None else int(bool(r['broken'])), *totals([r]))
    print('Complete triples only')
    print('way sessions solves broken faults seconds input written')
    for way in WAYS:
        side = [r for group in done for r in group if r['way'] == way]
        faults = [len(r['broken']) for r in side if r['broken'] is not None]
        counts = (sum(map(bool, faults)), sum(faults)) if len(faults) == len(side) else ('?', '?')
        print(way, len(side), sum(r['solved'] for r in side), *counts, *totals(side))
    print('Shared solves vs plain | pairs | plain seconds input written | relay seconds input written')
    for way in WAYS[1:]:
        pairs = [{r['way']: r for r in group if r['solved']} for group in done]
        both = [p for p in pairs if 'plain' in p and way in p]
        print(way, len(both), *totals([p['plain'] for p in both]), *totals([p[way] for p in both]))


@contextmanager
def server(args):
    engines = []

    def stop(number, frame):
        if engines:  # Unblock any warm-up thread waiting for the server.
            engines[0][1].kill()
        raise SystemExit(128 + number)

    with ExitStack() as stack:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT, signal.SIGALRM,
                    signal.SIGUSR1, signal.SIGUSR2, signal.SIGXCPU, signal.SIGXFSZ,
                    signal.SIGVTALRM, signal.SIGPROF):
            stack.callback(signal.signal, sig, signal.signal(sig, stop))
        with machine.servers(args.use, 1, 1, binary=args.server, weights=args.model, metal=MAC) as engines:
            yield engines


def watch(proc, low):
    """Stop our own server before the computer runs out of memory."""
    while proc.poll() is None:
        if level() < 2:
            low.set()
            proc.kill()
        time.sleep(2)


def run(args, groups, rows, log):
    paths = {'relay': scripts(args.relay_old), 'relay-new': scripts(args.relay_new)}
    identity = {k: hashlib.sha256((p / 'local.py').read_bytes()).hexdigest() for k, p in paths.items()}
    done, retries = history(groups, rows, identity)
    if len(done) == len(groups):
        return
    if retries > 1:
        raise RuntimeError('interrupted twice, no further retry')
    check_tools(args)
    cases = relay.prepare(PLAN, None)
    with server(args) as engines:
        warmup = []

        def record(**sample):
            warmup.append(sample)
            print(json.dumps(sample), flush=True)

        kernel.warm_slots(engines, 1, record)
        low = threading.Event()
        if MAC:
            threading.Thread(target=watch, args=(engines[0][1], low), daemon=True).start()
        for group in groups[len(done):]:
            for attempt in range(retries, 2):
                start = len(rows)
                for spec in group:
                    job = dict(spec, index=len(rows), relays=identity, attempt=attempt + 1)
                    if warmup:
                        job['warmup'], warmup = warmup, []
                    print(job['index'], job['host'], job['task'], job['way'], flush=True)
                    try:
                        row = kernel.execute(job, engines, threading.Barrier(1), cases,
                                             relays=paths, rg=args.rg if MAC else None)
                    except BaseException as exc:
                        row = dict(job, exit='launch failed' if isinstance(exc, Exception) else 'interrupted',
                                   solved=False, errors=[type(exc).__name__], seconds=None, broken=None, failed=None)
                        raise
                    finally:
                        log.write(json.dumps(row) + '\n')
                        log.flush()
                        os.fsync(log.fileno())
                        rows.append(row)
                    if engines[0][1].poll() is not None:
                        raise RuntimeError('stopped, less than 2% of memory free' if low.is_set() else 'server died')
                if not any(map(failed_host, rows[start:])):
                    break
            else:
                raise RuntimeError('measurement interrupted twice')
            retries = 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'run', 'report'))
    parser.add_argument('--out', type=Path, default=agent_host.CACHE / 'data/one-machine/runs.jsonl')
    for way in ('old', 'new'):
        parser.add_argument('--relay-' + way, type=Path, help='checkout, scripts directory or local.py')
    parser.add_argument('--server', type=Path, default=LOCAL / 'bin/engine/llama-b13747/llama-server')
    parser.add_argument('--model', type=Path, default=LOCAL / 'models' / MODEL)
    if not MAC:
        parser.add_argument('--tools', type=Path, default=Path('/content/tools'))
    parser.add_argument('--use', choices=tuple(SECONDS), default='small')
    parser.add_argument('--round', type=int, default=1, help='another round uses other seeds')
    args = parser.parse_args(argv)
    groups = list(schedule(args.round, args.use))
    if args.action == 'plan':
        for group in groups:
            for job in group:
                print(json.dumps(job))
        return
    if args.action == 'run':
        if not (args.relay_old and args.relay_new):
            parser.error('run needs --relay-old and --relay-new')
        if MAC:
            args.tools = agent_host.CACHE / 'hosts-cli'
        args.tools = args.tools.resolve()
        args.rg = LOCAL / 'bin/rg/rg' if MAC else args.tools / 'rg'
        args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('a+' if args.action == 'run' else 'r') as log:
        if args.action == 'run':
            fcntl.flock(log, fcntl.LOCK_EX | fcntl.LOCK_NB)
        log.seek(0)
        rows = [json.loads(line) for line in log]
        if args.action == 'run':
            run(args, groups, rows, log)
        done, _ = history(groups, rows, rows[0]['relays'] if rows else {})
        report(rows, done)


if __name__ == '__main__':
    main()

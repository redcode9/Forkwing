"""One disposable Linux machine, one calibration, whole comparison groups."""
import math, os, signal, subprocess, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from pathlib import Path
from bench import every_agent, every_task
from bench.cloud import comparisons, failed_host, hosts, machine, pack, restore

READ, WRITE, MAC_SECONDS = 89495, 36775, 2098.2

def calibrate(samples, seconds, servers, size):
    eligible = {n: rows for n, rows in samples.items()
                if (n % size == 0 or n == 1 and servers == size)
                and len(rows) == servers * n and all(r['write'] >= 8 for r in rows)}
    if not eligible:
        raise RuntimeError('no equal slots at 8 output tokens/s')
    width = max(eligible, key=lambda n: sum(r['write'] for r in eligible[n]))
    rows = eligible[width]
    times = [READ / r['read'] + WRITE / r['write'] for r in rows]
    return dict(width=width, seconds=math.ceil(seconds * sum(times) / len(times) / MAC_SECONDS),
                read=sum(r['read'] for r in rows), write=sum(r['write'] for r in rows), servers=servers)

def schedule(plan, rows, clock, machine_id):
    weak, smoke = plan['suite'] == 'weak', plan['suite'] == 'smoke'
    if weak:
        from bench import local_compare
        jobs = [('driver' if way == 'driver' else 'opencode', t, rep, way)
                for t, rep, way in local_compare.schedule(local_compare.TASKS)]
    else:
        jobs = [(h, t, rep, way) for t, rep, way in every_agent.plan(False)
                for h in hosts.agent_host.FOLDERS if not smoke or (t, rep) == ('spelling', 1)]
        jobs.sort(key=lambda j: (every_agent.TASKS.index(j[1]), j[2], j[0]))
    size = 3 if weak else 2
    width, count = clock['width'], clock['servers'] * clock['width']
    scored, retries = comparisons(plan, rows)
    if count % size or len(scored) > len(jobs):
        raise ValueError('partial comparison')
    for row in rows:
        if tuple(row[k] for k in ('host', 'task', 'rep', 'way')) != jobs[row['order']] or row['model'] != plan['model']:
            raise ValueError('schedule changed')
    waves = []
    for i, order in enumerate(retries + list(range(len(scored), len(jobs)))):
        host, task, rep, way = jobs[order]
        if not waves or len(waves[-1]) == count or (weak and waves[-1][0]['rep'] != rep):
            waves.append([])
        gpu, slot = divmod(len(waves[-1]), width)
        waves[-1].append(dict(index=len(rows) + i, order=order, host=host, task=task, rep=rep, way=way,
                            model=plan['model'], synthetic=smoke, local=True, named=False,
                            gpu=gpu, slot=slot, machine=machine_id, rate=clock))
    return waves

def fixture(ready=None):
    case = every_task.SUITE['caller']
    if ready:
        ready.wait(timeout=10)
    then = time.monotonic()
    if any(every_task.grade('caller', {**case['base'], **case['reference']}).values()):
        raise RuntimeError('caller reference failed under load')
    return time.monotonic() - then

def execute(job, engines, barrier, output):
    port, proc = engines[job['gpu']]
    with machine.proxy(port, job['slot'], job['host']) as (url, calls):
        if job['way'] in every_agent.WAYS:
            machine.request(port, f"/slots/{job['slot']}?action=erase", {})
        barrier.wait(timeout=20)
        result = hosts.trial(job, url, proc, output)
        if result is None:
            raise RuntimeError('server died')
        result.update(wire=machine.WIRE[job['host']], http=calls)
        if 200 not in calls:
            result.update(solved=False, errors=result.get('errors', []) + ['no local reply'])
        return {**result, **job}

def dispatch(waves, engines, seconds, weak, save, deadline, output):
    for wave in waves:
        if time.monotonic() + seconds + (240 if weak else 25) >= deadline:
            return
        save(start=wave)
        ready = threading.Barrier(len(wave))
        stop = False
        with ThreadPoolExecutor(len(wave)) as pool:
            jobs = {pool.submit(execute, job, engines, ready, output): job for job in wave}
            for future in as_completed(jobs):
                job = jobs[future]
                try:
                    row = future.result()
                except Exception as exc:
                    ready.abort()
                    row = dict(job, exit='launch failed', solved=False, errors=[type(exc).__name__],
                               seconds=None, tokens=None, failed=None, broken=None, checked=None,
                               loaded=None, usd=None)
                save(finish=row)
                stop |= failed_host(row)
        if stop and not wave[0]['synthetic']:
            print('Stopped after a host or measurement failure', flush=True)
            return

def report(plan, rows, suite, retries=()):
    if plan['suite'] == 'smoke':
        return dict(connected=sum(200 in r.get('http', []) for r in rows), solved=sum(r['solved'] for r in rows))
    if plan['suite'] == 'weak':
        verdict = suite.grade(rows)
        if any(map(failed_host, rows)):
            for key in ('keep', 'ship_off'):
                if retries or verdict[key]:
                    verdict[key] = None
        return dict(verdict=verdict)
    checked = [dict(r, errors=['host failure']) if failed_host(r) else r for r in rows]
    return dict(table=list(suite.table(checked, cloud=True)))

def run(plan, prior, target, slug):
    smoke, weak = plan['suite'] == 'smoke', plan['suite'] == 'weak'
    limit = 900 if smoke else 11 * 3600
    deadline = time.monotonic() + limit
    signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
    signal.alarm(limit)
    tempfile.tempdir = '/tmp'
    output = Path('/kaggle/working' if target == 'kaggle' else '/content') / slug
    output.mkdir(mode=0o700)
    path = (output.parent if target == 'kaggle' else output) / 'records'
    path.touch(mode=0o600, exist_ok=False)
    rows = restore(plan, prior)
    path.write_text(''.join(pack(e) + '\n' for e in prior))
    machine_id = target + '/' + slug

    def save(**fields):
        record = dict(plan=plan, seq=len(prior), machine=machine_id, **fields)
        line = pack(record)
        with path.open('a') as stream:
            print(line, file=stream, flush=True)
            os.fsync(stream.fileno())
        prior.append(record)
        print('FW1 ' + line, flush=True)

    cards = subprocess.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'],
                                    text=True).splitlines()
    if len(cards) != (1 if target == 'colab' else 2) or not all('T4' in c for c in cards):
        raise RuntimeError('unexpected T4 allocation')
    with ExitStack() as stack:
        tools = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        machine.install(tools, weak)
        hosts.configure(tools, weak)
        protection = hosts.egress()
        print(protection, flush=True)
        hosts.verify(weak)
        save(judges='passed', network=protection, cards=cards, fixture_alone_s=fixture())
        machine.weights(plan['model'])
        loads = (1, 2, 3, 4) if weak else (1, 2, 4)
        for capacity in reversed(loads):
            try:
                engines = stack.enter_context(machine.servers(plan['model'], capacity, len(cards)))
                break
            except RuntimeError as exc:
                save(unavailable=capacity, reason=str(exc))
                if capacity == 1:
                    raise
        samples = {}
        for n in loads:
            if n <= capacity:
                samples[n] = machine.measure(engines, n, fixture)
                save(load=n, samples=samples[n])
        if weak:
            from bench import local_compare as suite
        else:
            suite = every_agent
        clock = calibrate(samples, suite.SECONDS, len(engines), 3 if weak else 2)
        waves = schedule(plan, rows, clock, machine_id)
        for port, _ in engines:
            (suite.check_server if weak else machine.check_wire)(port)
        if weak:
            suite.rehearse(engines[0][0], output)
        if smoke:
            clock['seconds'] = min(clock['seconds'], int((deadline - time.monotonic() - 40) / len(waves)) - 10)
            if clock['seconds'] < 1:
                raise TimeoutError('no smoke time left')
        save(clock=clock)
        suite.SECONDS = clock['seconds']
        dispatch(waves, engines, suite.SECONDS, weak, save, deadline, output)
        rows = restore(plan, prior)
        scored, retries = comparisons(plan, rows)
        save(reserved=len(rows), retries=retries, **report(plan, scored, suite, retries))

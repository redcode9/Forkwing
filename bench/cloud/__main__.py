"""Prepare or collect a private Kaggle kernel or a free Colab T4 run."""
import argparse, base64, fcntl, hashlib, io, json, os, re, secrets, signal, subprocess, sys, tarfile, tempfile, time
from pathlib import Path
from . import comparisons, pack, relay, restore, unpack

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path.home() / '.cache/forkwing-bench'
STORE = CACHE / 'data/next/kaggle'
BIN = Path.home() / '.local/bin'
KG = CACHE / 'next/kaggle/kg'
TOTAL = dict(smoke=8, matrix=120, weak=48)
MODULES = """__init__ activation_sandbox agent_host revisions betting paired runner report efficiency
competitive compare isolated workflows hosted_check every_task every_agent real_bugs arms quality
backlog_check broken_results trap_tickets codex_check final_check codex_read pi_activation
opencode_activation common_host local_pilot""".split()
FILES = ['bin/forkwing.mjs', 'package.json', 'skills/forkwing/SKILL.md',
         'skills/forkwing/references', 'skills/forkwing/scripts/check.py', 'skills/forkwing/scripts/look.py',
         'bench/fixtures/activation_tasks.json', 'bench/fixtures/large', 'tests/unit/test_every_task.py',
         *['bench/manifests/' + m + '.json' for m in
           ('arms', 'workflows', 'codex-check', 'final-check', 'trap-tickets', 'local-pilot')]]
BOOT = r'''import base64, hashlib, io, os, subprocess, sys, tarfile, tempfile
data = base64.b64decode({archive!r}, validate=True)
if hashlib.sha256(data).hexdigest() != {digest!r}: raise ValueError('archive')
with tempfile.TemporaryDirectory(dir='/tmp') as root:
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(root, **({{"filter": "data"}} if hasattr(tarfile, "data_filter") else {{}}))
    with open(os.path.join(root, 'config'), 'w') as config:
        config.write('{config}')
    with open(os.path.join(root, 'job.py'), 'w') as script:
        script.write("from bench.cloud import kernel, unpack\nkernel.run(*unpack(open('config').read()))")
    with subprocess.Popen([sys.executable, '-u', 'job.py'], cwd=root, stdout=subprocess.PIPE, text=True) as job:
        for line in job.stdout:
            print(line, end='', flush=True)
        if job.wait(): raise RuntimeError('kernel stopped', job.returncode)
'''

def private(data):
    return re.search(rb'/(Users|home)/[\w.-]+/|-----BEGIN .*PRIVATE KEY-----', data)


def private_tasks(data):
    # Allow only the three reserved documentation domains in synthetic addresses.
    domains = re.findall(rb'[\w.+-]+@([\w.-]+\.\w+)', data)
    return private(data) or any(d.lower() not in (b'example.com', b'example.net', b'example.org') for d in domains)


def archive(ref, suite, preview=False):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)
    commit = git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}').decode().strip()
    modules = MODULES + (['local_compare', 'local_driver', 'local_tasks'] if suite == 'weak' else [])
    files = FILES + ['bench/' + m + '.py' for m in modules]
    if git('ls-tree', commit, 'bench/cloud'):
        files += ['bench/cloud/' + m + '.py' for m in ('__init__', 'kernel', 'machine', 'hosts')]
        if suite.startswith('relay-'):
            if git('ls-tree', commit, 'bench/cloud/relay.py'):
                files.append('bench/cloud/relay.py')
            elif preview:
                print('Preview only. This commit lacks the relay benchmark.')
            else:
                raise ValueError('choose a commit with the relay benchmark')
            for name in ('local', 'local_hosts'):
                path = 'skills/forkwing/scripts/' + name + '.py'
                if git('ls-tree', commit, path):
                    files.append(path)
    elif preview:
        print('Preview only. This commit lacks bench/cloud.')
    else:
        raise ValueError('choose a commit that includes bench/cloud')
    data = git('archive', '--format=tar.gz', commit, '--', *files)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            path = Path(member.name)
            if not member.isdir() and (not member.isfile() or any(p.startswith('.') for p in path.parts)
                    or path.suffix not in ('.md', '.py', '.txt', '.json', '.mjs')
                    or private(tar.extractfile(member).read())):
                raise ValueError('review archive member ' + member.name)
    return commit, data

def owner():
    name = os.environ.get('KAGGLE_USERNAME')
    if not name:
        probe = CACHE / 'next/kaggle/probe/kernel-metadata.json'
        name = json.loads(probe.read_text())['id'].split('/')[0]
    if not re.fullmatch('[a-z0-9_-]+', name):
        raise ValueError('invalid Kaggle account')
    return name

def kaggle(*args):
    installed = BIN == Path.home() / '.local/bin'
    tool = KG if installed and KG.is_file() else BIN / 'kaggle'
    if installed and args[0] == 'status':
        with (STORE / 'last-status').open('a+') as stamp:
            fcntl.flock(stamp, fcntl.LOCK_EX)
            stamp.seek(0)
            delay = float(stamp.read() or 0) + 30 - time.time()
            if delay > 0:
                time.sleep(delay)
            stamp.seek(0)
            stamp.truncate()
            stamp.write(str(time.time()))
    return subprocess.check_output([tool, 'kernels', *args], text=True, stderr=subprocess.STDOUT)

def remote(folder):
    if not re.fullmatch('forkwing-(smoke|matrix|weak|relay-dev|relay-final)-(ornith|small|qwen)'
                        '(-[a-f0-9]{6})?-[a-f0-9]{16}', folder.name):
        raise ValueError('invalid run')
    key = owner() + '/' + folder.name
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        kaggle('pull', key, '-m', '-p', tmp)
        meta = json.loads((Path(tmp) / 'kernel-metadata.json').read_text())
        if meta['id'] != key or meta['is_private'] is not True:
            raise ValueError('expected our private kernel')
    return key

def events(folder):
    try:
        return [unpack(line) for line in (folder / 'records').read_text().splitlines()]
    except (FileNotFoundError, ValueError) as exc:
        raise SystemExit('Missing or damaged log. Recover the full records before resuming.') from exc

def receive(folder, plan, lines, raw=False):
    seen = events(folder)
    for line in lines:
        if not raw and 'FW1 ' not in line:
            print(line.rstrip(), flush=True)
            continue
        line = line.strip() if raw else line.split('FW1 ', 1)[1].strip()
        event = unpack(line)
        i = event['seq']
        if 0 <= i < len(seen) and event == seen[i]:
            continue
        if i != len(seen) or event['machine'].split('/')[-1] != folder.name:
            raise ValueError('missing or conflicting record')
        seen.append(event)
        rows = restore(plan, seen)
        with (folder / 'records').open('a') as out:
            print(line, file=out, flush=True)
            os.fsync(out.fileno())
        print('record', i, 'sessions', len(rows), flush=True)

def export(folder, plan):
    seen = events(folder)
    rows = restore(plan, seen)
    for name, items in [('runs', rows), ('events', seen)]:
        (folder / (name + '.jsonl')).write_text(''.join(json.dumps(r) + '\n' for r in items))
    print(folder.name, len(rows), 'sessions reserved')
    if plan['suite'].startswith('relay-'):
        scored, retries = comparisons(plan, rows)
        summary = relay.report(plan, scored, retries)
        if not known_count(seen, rows, 'kaggle/' + folder.name):
            summary['verdict'] = 'incomplete'
        if plan.get('standin'):
            print('Pass-through only. No relay results.')
        print(*summary.pop('table'), sep='\n')
        print(json.dumps(summary))
        earlier = [r for r in rows if scored[r['order']]['index'] != r['index']]
        if earlier:
            print('First attempts replaced after interruption', *relay.secondary(plan, earlier), sep='\n')
        return seen, rows
    waves = [sorted({job['rep'] for job in e['start']}) for e in seen if 'start' in e]
    for i, rounds in enumerate(waves, 1):
        label = 'One round' if len(rounds) == 1 else 'Mixed rounds'
        print(f'Wave {i}. {label} {rounds}.')
    if any(len(rounds) != 1 for rounds in waves):
        print('No verdict. Report solves and tokens only.')
    if seen and 'connected' in seen[-1]:
        print('Smoke out of 8. Connected {connected}. Solved {solved}.'.format(**seen[-1]))
    return seen, rows

def complete(prior, rows, machine):
    return (bool(prior) and prior[-1]['machine'] == machine and 'start' not in prior[-1]
            and prior[-1].get('reserved') == len(rows))

def known_count(prior, rows, machine):
    # A relay wave records its full reservation before either side starts.
    if complete(prior, rows, machine):
        return True
    for event in reversed(prior):
        if event['machine'] != machine:
            break
        if 'finish' not in event:
            return 'start' in event and event.get('reserved') == len(rows)
    return False

def check_count(prior, rows, machine):
    if not known_count(prior, rows, machine):
        raise SystemExit('Unknown reservations. Recover the full records before resuming.')

def resume(plan, prior, rows, machine):
    check_count(prior, rows, machine)
    scored, retries = comparisons(plan, rows)
    if len(scored) == total(plan) and not retries:
        raise SystemExit('all comparisons complete')

def stream(folder, plan, cmd, cwd=None):
    with subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, text=True, start_new_session=True,
                          env=dict(os.environ, PYTHONUNBUFFERED='1')) as proc:
        try:
            receive(folder, plan, proc.stdout)
            return proc.wait()
        except BaseException:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
            raise

def collect(folder, plan):
    key = remote(folder)
    limited = re.compile(r'\b429\b|rate.limit|too many requests')
    while True:
        try:
            status = kaggle('status', key).lower()
        except subprocess.CalledProcessError as exc:
            status = (exc.output or '').lower()
            if not limited.search(status):
                raise
        if limited.search(status):
            print('Kaggle rate limited. Waiting 90 seconds.', flush=True)
            time.sleep(90)
        elif re.search(r'\b(complete|error|cancelled|canceled)\b', status):
            break
        else:
            time.sleep(30)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        try:
            kaggle('output', key, '-p', tmp, '--file-pattern', '^records$')
        except subprocess.CalledProcessError:
            print('Kaggle output unavailable. Checking the final log.')
        records = Path(tmp) / 'records'
        log = Path(tmp) / (folder.name + '.log')
        if records.exists():
            receive(folder, plan, records.read_text().splitlines(), True)
        seen = events(folder)
        if complete(seen, restore(plan, seen), 'kaggle/' + folder.name):
            return
        content = log.read_text() if log.exists() else kaggle('logs', key)
        (folder / 'kernel.log').write_text(content)
        receive(folder, plan, re.findall(r'FW1 ([a-zA-Z0-9.+/=]+)', content), True)
    seen = events(folder)
    check_count(seen, restore(plan, seen), 'kaggle/' + folder.name)

def push(a, pointer, plan, data, prior, cases=None):
    slug = pointer.name + '-' + secrets.token_hex(8)
    folder = STORE / slug
    folder.mkdir(mode=0o700)
    (folder / 'plan.json').write_text(json.dumps(plan))
    (folder / 'records').write_text(''.join(pack(e) + '\n' for e in prior))
    state = folder / 'status'
    print(slug, flush=True)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        (Path(tmp) / 'run.py').write_text(BOOT.format(archive=base64.b64encode(data).decode(),
            digest=plan['archive'], config=pack([plan, prior, a.on, slug] + ([cases] if cases else []))))
        if a.on == 'kaggle':
            meta = dict(id=owner() + '/' + slug, title=slug, code_file='run.py', language='python',
                        kernel_type='script', is_private=True, enable_gpu=True, enable_internet=True,
                        dataset_sources=[], competition_sources=[], kernel_sources=[], model_sources=[])
            (Path(tmp) / 'kernel-metadata.json').write_text(json.dumps(meta))
        link = folder / 'latest'
        link.write_text(a.on + ' ' + slug)
        link.replace(pointer)
        try:
            if a.on == 'kaggle':
                msg = kaggle('push', '-p', tmp, '--accelerator', 'NvidiaTeslaT4')
                if slug not in msg or 'error' in msg.lower():
                    raise SystemExit('check Kaggle push for ' + slug)
                return collect(folder, plan)
            state.write_text('running')
            cmd = [BIN / 'colab', '--config', folder / 'session.json', 'run', '-s', slug,
                   '--gpu', 'T4', '--timeout', '0', 'run.py']
            if stream(folder, plan, cmd, tmp):
                raise SystemExit('Colab refused the card or stopped. Saved records kept. No fallback.')
            state.write_text('complete')
        finally:
            if state.exists() and state.read_text() == 'running':
                state.write_text('stopped')
            export(folder, plan)

def total(plan):
    if plan['suite'].startswith('relay-'):
        return len(relay.tasks(plan)) * len(relay.HOSTS) * 2
    return TOTAL[plan['suite']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'push', 'pull', 'status'])
    parser.add_argument('--on', choices=['kaggle', 'colab'], default='kaggle')
    parser.add_argument('--suite', choices=(*TOTAL, 'relay-dev', 'relay-final'), default='smoke')
    parser.add_argument('--model', choices=['ornith', 'qwen', 'small'], default='ornith')
    parser.add_argument('--commit', default='HEAD')
    parser.add_argument('--run', help='pull a saved Kaggle run by folder name')
    parser.add_argument('--tasks', type=Path, help='external folder with twelve relay-final JSON tasks')
    parser.add_argument('--without', help='comma-separated relay parts to omit in development')
    parser.add_argument('--think', metavar='FIRST,LATER', help='relay token limits before and after tools, or none')
    parser.add_argument('--resume', action='store_true', help='continue the counted queue on this target')
    parser.add_argument('--follow', action='store_true', help=argparse.SUPPRESS)
    a = parser.parse_args()
    if a.run and (a.action != 'pull' or a.on != 'kaggle'):
        parser.error('--run is for Kaggle pull')
    testing = a.suite.startswith('relay-')
    if testing and a.on != 'kaggle':
        parser.error('relay comparisons need two T4s')
    if a.think is not None and (not testing or not re.fullmatch(r'[0-9]+,[0-9]+|none', a.think)):
        parser.error('use --think FIRST,LATER or --think none with a relay suite')
    a.think = a.think or ''
    parts = a.without.split(',') if a.without is not None else []
    if parts and (a.suite != 'relay-dev' or set(parts) - set(relay.PARTS) or len(set(parts)) != len(parts)):
        parser.error('use --without with relay-dev and distinct parts from ' + ', '.join(relay.PARTS))
    without = ','.join(sorted(parts))
    cases = None
    if a.tasks and a.suite != 'relay-final':
        parser.error('--tasks is for relay-final')
    if a.suite == 'relay-final' and a.action in ('push', 'plan'):
        if not a.tasks or a.tasks.resolve().is_relative_to(ROOT):
            parser.error('use --tasks with a folder outside the repository')
        try:
            cases = relay.holdout(a.tasks)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        data = json.dumps(cases).encode()
        if private_tasks(data):
            parser.error('review tasks for private data')
    if a.resume and (a.action != 'push' or a.suite == 'smoke'):
        parser.error('resume applies to counted pushes only')
    if a.suite == 'weak' and a.model != 'ornith' or a.model == 'qwen' and a.on == 'colab':
        parser.error('weak needs Ornith. Qwen4 needs two cards')
    pointer = STORE / f'forkwing-{a.suite}-{a.model}'
    if a.suite == 'relay-dev' and (without or a.think):
        pointer = STORE / (pointer.name + '-' + hashlib.sha256((without + a.think).encode()).hexdigest()[:6])
    if a.action in ('push', 'plan'):
        commit, data = archive(a.commit, a.suite, a.action == 'plan')
        plan = dict(commit=commit, archive=hashlib.sha256(data).hexdigest(), suite=a.suite, model=a.model)
        if testing:
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                standin = 'skills/forkwing/scripts/local.py' not in tar.getnames()
            plan.update(without=without, think=a.think, standin=standin)
            if standin:
                print('Missing local.py. Development pass-through only.')
                if a.action == 'push' and (cases or without or a.think):
                    parser.error('this comparison requires the real relay')
            if cases:
                from bench.runner import digest
                plan.update(tasks=sorted(cases), digest=digest(cases))
        print(a.on, plan, len(data), 'bytes', total(plan), 'sessions')
        if a.action == 'plan':
            return
    STORE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with pointer.with_suffix('.lock').open('a') as lock:
        if a.action == 'push':
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prior = []
        if a.action != 'push' or a.resume:
            target, slug = ('kaggle', a.run) if a.run else pointer.read_text().split()
            if target not in ('kaggle', 'colab') or not re.fullmatch(pointer.name + '-[a-f0-9]{16}', slug):
                parser.error('invalid run')
            folder = STORE / slug
            original = json.loads((folder / 'plan.json').read_text())
            if a.action == 'status':
                return print(kaggle('status', remote(folder)) if target == 'kaggle' else (folder / 'status').read_text())
            if target == 'kaggle':
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                collect(folder, original)
            prior, rows = export(folder, original)
            if a.action == 'pull':
                return
            if original != plan:
                parser.error('resume requires the original commit, options and tasks')
            resume(plan, prior, rows, target + '/' + slug)
        elif pointer.exists() and a.suite not in ('smoke', 'relay-dev'):
            parser.error('existing comparison. Use --resume')
        push(a, pointer, plan, data, prior, cases)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    main()

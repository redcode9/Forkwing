"""Linux adapters for the disposable, secret-free kernel only."""
import ctypes, errno, json, os, re, runpy, select, shutil, signal, subprocess, sys, tempfile, threading, time, unittest
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

SESSION = threading.local()
FIRST = 45000
JUDGE = 46000

def offline():
    """No new sockets, including from children. There are no inherited network FDs."""
    lib = ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0x7fff0000))
    if not ctx:
        raise RuntimeError('seccomp unavailable')
    for name in (b'socket', b'io_uring_setup'):
        number = lib.seccomp_syscall_resolve_name(name)
        if number < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, number, 0):
            raise RuntimeError('cannot block sockets')
    if lib.seccomp_load(ctx):
        raise RuntimeError('cannot apply offline filter')


# The wrapper runs after Popen, before any untrusted command. No threaded preexec_fn.
if __name__ == '__main__':
    uid = int(sys.argv[1])
    os.setgroups([])
    os.setgid(uid)
    os.setuid(uid)
    if uid == JUDGE:
        offline()
    os.execvp(sys.argv[2], sys.argv[2:])


from bench import agent_host, every_agent, every_task, hosted_check, isolated
from bench.activation_sandbox import run_host
from bench.runner import digest

def egress():
    # A container without NET_ADMIN cannot install these rules.
    for tool in ('iptables', 'ip6tables'):
        if not shutil.which(tool) or subprocess.run(
                [tool, '-I', 'OUTPUT', '!', '-o', 'lo', '-m', 'owner', '--uid-owner',
                 f'{FIRST}-{JUDGE}', '-j', 'REJECT'], capture_output=True).returncode:
            return 'unverified: outside network may be reachable'
    return 'outside loopback rejected by uid'

def prefix(top, judge=False):
    uid = JUDGE if judge else SESSION.uid
    for p in [top, *top.rglob('*')]:
        if judge:
            if not p.is_symlink():
                os.chown(p, -1, JUDGE)
                p.chmod(0o750 if p.is_dir() else 0o640)
        else:
            os.chown(p, uid, uid, follow_symlinks=False)
    return [sys.executable, '-I', str(Path(__file__).resolve()), str(uid)]

def guard(top, *, offline=False, shell=False):
    if shell:
        return []  # Bash already runs as the session user.
    if not offline:
        raise ValueError('missing offline judge')
    return prefix(top, True)

def child(root, source, request, seconds):
    code = "import sys, resource\nresource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))\nsys.path.insert(0,'.')\n"
    code += "import json\nexec(json.loads(sys.stdin.readline()))"
    cmd = prefix(root, True) + [sys.executable, '-ISB', '-c', code]
    data = json.dumps(source) + '\n' + json.dumps(request)
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.run(cmd, input=data.encode(), cwd=root, timeout=seconds,
                              env={'HOME': str(root), 'LC_ALL': 'C'}, stdout=out, stderr=err)
        if proc.returncode or max(out.tell(), err.tell()) >= isolated.LIMIT:
            raise RuntimeError('offline test failed')
        out.seek(0)
        return out.read()

def leftovers(*_):
    count = 0
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid == SESSION.uid:
                os.kill(int(p.name), signal.SIGKILL)
                count += 1
        except (FileNotFoundError, ProcessLookupError):
            pass
    return count

def configure(tools, weak):
    if sys.platform != 'linux' or os.getuid() != 0:
        raise RuntimeError('requires a disposable root Linux kernel')
    agent_host.guard = guard
    isolated.child = child
    agent_host.SYSTEM = str(tools) + ':/usr/local/bin:/usr/bin:/bin'
    agent_host.binary = lambda name, top: [str(tools / name)]

    def isolate(name, cmd, top, env, port, login):
        if login or not port:
            raise ValueError('local endpoint required')
        if name == 'codex':
            # Use the outer UID boundary instead of nested user namespaces.
            pos = cmd.index(agent_host.PROFILE[1]) - 1
            cmd[pos:pos + len(agent_host.PROFILE)] = ['--sandbox', 'danger-full-access']
        env.update(USER='runner', LOGNAME='runner', LANG='C.UTF-8')
        return prefix(top)

    agent_host.isolation = isolate
    if weak:
        from bench import common_host, local_compare
        local_compare.LOCAL = tools
        for target, name in [('opencode/package/bin/opencode', 'legacy'), ('rg/rg', 'rg')]:
            p = tools / 'bin' / target
            p.parent.mkdir(parents=True, exist_ok=True)
            p.symlink_to(tools / name)
        (tools / 'bin/hostdeps').mkdir()
        common_host.sandbox = lambda *args: ''
        common_host.stop_leftovers = leftovers

        def launch(profile, project, env, cmd, timeout):
            env.update(SHELL='/bin/bash', LANG='C.UTF-8', NO_PROXY='127.0.0.1',
                       HTTP_PROXY='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1')
            return run_host(None, project, env, prefix(project.parent) + cmd, timeout)
        common_host.run_host = launch

def verify_privacy(top):
    """Look at a running judge as the first session user."""
    project = top / 'project'
    project.mkdir()
    (project / 'example.py').write_text('pass')
    cmd = prefix(top, True) + [sys.executable, '-ISB', '-']
    inspect = """import os, sys
pid, *paths = sys.argv[1:]
cmd = open('/proc/' + pid + '/cmdline', 'rb').read()
if not cmd or b'private-check' in cmd or any(os.access(p, os.R_OK) or os.access(p, os.X_OK) for p in paths):
    sys.exit(1)
"""
    with subprocess.Popen(cmd, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as judge:
        try:
            judge.stdin.write(b"import signal\nprint('private-check', flush=True)\nsignal.pause()")
            judge.stdin.close()
            if not select.select([judge.stdout], [], [], 5)[0] or judge.stdout.readline() != b'private-check\n':
                raise RuntimeError('judge probe failed')
            subprocess.run([sys.executable, '-ISB', '-c', inspect, str(judge.pid), top, project,
                            project / 'example.py', Path.cwd()], cwd='/tmp', check=True, timeout=5,
                           user=FIRST, group=FIRST, extra_groups=[])
        finally:
            judge.kill()

def verify(weak):
    if digest(every_task.SUITE) != every_agent.PIN:
        raise RuntimeError('changed matrix')
    probe = """import socket
try: socket.socket()
except PermissionError: print('blocked')
"""
    with tempfile.TemporaryDirectory() as tmp:
        if child(Path(tmp), probe, {}, 5).strip() != b'blocked':
            raise RuntimeError('judge network open')
        verify_privacy(Path(tmp))
    every_task.verify()
    tests = runpy.run_path('tests/unit/test_every_task.py')['Graders']
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(tests))
    if not result.wasSuccessful() or result.testsRun != 5 or result.skipped:
        raise RuntimeError('matrix grader examples failed')
    if weak:
        from bench import local_compare
        for task, (_, base, dirty, checks) in local_compare.cases(None).items():
            files = {**base, **dirty}
            ref = hosted_check.sources(hosted_check.LARGE / task / 'reference')
            if not ref:
                ref = {p: text for p, text in every_task.SUITE['list']['reference'].items() if p in files}
            wrong = hosted_check.failures(files, checks)
            right = hosted_check.failures({**files, **ref}, checks)
            if len(wrong) < min(5, len(checks)) or right:
                raise RuntimeError('weak grader failed: ' + task)
    print('offline judge passed all controls', flush=True)

def trial(job, port, proc, folder):
    SESSION.uid = FIRST + job['index']
    try:
        if job['way'] in every_agent.WAYS:
            row = dict(job, model='local', local=True, suite=every_agent.PIN, named=False)
            with tempfile.TemporaryDirectory() as tmp:
                every_agent.trial(row, f'http://127.0.0.1:{port}/v1', Path(tmp) / 'trial')
            return row
        from bench import local_compare
        task = job['task']
        return local_compare.trial(port, task, job['rep'], job['way'],
                                   local_compare.cases(None)[task], None, proc, folder)
    finally:
        leftovers()


@contextmanager
def endpoint(job, port, top, env, deadline, scripts=None):
    """Start the reviewed script under the session uid, outside the project."""
    from . import machine
    upstream = f'http://127.0.0.1:{port}'
    if job['way'] == 'plain':
        yield upstream + '/v1'
        return
    if job['standin']:
        with machine.proxy(port, job['slot'], job['host']) as (other, _):
            yield f'http://127.0.0.1:{other}/v1'
        return

    mac = scripts is not None and sys.platform == 'darwin'
    scripts = scripts or Path('skills/forkwing/scripts')
    for name in ('local.py', 'local_hosts.py'):
        if (scripts / name).is_file():
            shutil.copyfile(scripts / name, top / name)
    guard_cmd = agent_host.guard(top, port=port, server=True) if mac else prefix(top)
    cmd = guard_cmd + [sys.executable, str(top / 'local.py'), 'serve', '--upstream', upstream,
                         '--port', '0', '--model', 'local', '--project', str(top / 'project'),
                         '--timeout', str(deadline - time.monotonic())]
    if job['without']:
        cmd.extend(['--without', job['without']])
    if job.get('think'):
        cmd.extend(['--think', job['think']])
    with subprocess.Popen(cmd, cwd=top, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            if not select.select([proc.stdout], [], [], 10)[0]:
                raise TimeoutError('relay startup')
            info = json.loads(proc.stdout.readline(4096))
            url = info['url'].rstrip('/').removesuffix('/v1') + '/v1'
            if not agent_host.loopback(url) or info['pid'] != proc.pid or proc.poll() is not None:
                raise RuntimeError('invalid relay')
            yield url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
            try:
                SESSION.parts = {k: v for k, v in json.loads(proc.stdout.readline(4096)).items()
                                 if isinstance(v, int)}
            except ValueError:
                pass


def legacy(top, env, url, prompt):
    # OpenCode 1 uses a different provider schema and has no --standalone.
    env.update(OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_MODELS_FETCH='true',
               NO_PROXY='127.0.0.1', HTTP_PROXY='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1')
    config = top / 'home/.config/opencode'
    config.mkdir(parents=True)
    provider = dict(npm='@ai-sdk/openai-compatible', name='Fixture', options=dict(baseURL=url, apiKey='none'),
                    models=dict(local=dict(name='local', limit=dict(context=32768, output=8192))))
    (config / 'opencode.json').write_text(json.dumps(dict(model='fixture/local', small_model='fixture/local',
                                                         provider=dict(fixture=provider))))
    return [*agent_host.binary('legacy', top), 'run', '--format', 'json', '--title', 'Task', prompt]


def tested(text):
    """Validate every event, even after spotting a test command."""
    found = False
    for line in text.split('\n'):
        if not line.strip():
            continue
        event = json.loads(line)
        if not isinstance(event, dict) or not isinstance(event.get('type'), str) or not event['type']:
            raise ValueError('invalid event')
        part = event.get('part') or {}
        args = [event.get('item'), event.get('args'), (part.get('state') or {}).get('input')]
        message = event.get('message') if event['type'] == 'assistant' else None
        for block in (message or {}).get('content') or []:
            if isinstance(block, dict) and block.get('type') == 'tool_use':
                args.append(block.get('input'))
        for data in args:
            if isinstance(data, dict) and isinstance(data.get('command'), str) and re.search(
                    r'\b(?:pytest|unittest|npm test|node --test|(?:python[\d.]*|node)\s+\S*test\S*|assert)\b',
                    data['command']):
                found = True
    return found


def relay_trial(job, port, case, *, relays=None, rg=None):
    from . import relay
    host = job['host']
    name = 'opencode' if host == 'opencode1' else host
    SESSION.uid = FIRST + job['index']
    SESSION.parts = {}
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp).resolve()
        work = top / 'project'
        env, _, prompt = agent_host.setup(top, name, 'plain', case)
        if rg:
            shutil.copy2(rg, top / 'bin/rg')
        if host == 'claude':
            env['ENABLE_TOOL_SEARCH'] = 'false'
        start = time.monotonic()
        deadline = start + job['rate']['seconds']
        try:
            scripts = relays.get(job['way']) if relays is not None else None
            with endpoint(job, port, top, env, deadline, scripts) as url:
                cmd = (legacy(top, env, url, prompt) if host == 'opencode1'
                       else agent_host.command(name, 'local', prompt, top, env, url))
                prefix_cmd = agent_host.isolation(name, cmd, top, env, urlsplit(url).port, None)
                try:
                    result = run_host(None, work, env, prefix_cmd + cmd, deadline - time.monotonic(), capture=True)
                    code, output = result.returncode, result.stdout
                except subprocess.TimeoutExpired as exc:
                    code, output = 'timeout', exc.stdout or b''
                elapsed = time.monotonic() - start
        finally:
            if relays is None:  # Only the disposable cloud kernel owns entire UIDs.
                leftovers()
        ran_test = None
        try:
            if code == 'timeout' and output and not output.endswith(b'\n'):
                # The kill can split the last event, even inside a UTF-8 character.
                complete, _, tail = output.rpartition(b'\n')
                try:
                    json.loads(tail)
                except ValueError:
                    output = complete
            text = output.decode()
            ran_test = tested(text)
            receipt = agent_host.receipt(name, 'local', text, top, True)
            errors = [e for e in receipt['errors'] if e not in ('missing tokens', 'missing worker usage')]
            if receipt['loaded']:
                errors.append('unexpected skill')
        except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, RecursionError, OverflowError) as exc:
            stage = 'events' if ran_test is None else 'receipt'
            errors = ['invalid receipt', stage + ' ' + type(exc).__name__]

        def read(path):
            try:
                return path.read_text(encoding='utf8')
            except UnicodeDecodeError:
                if 'invalid UTF-8' not in errors:
                    errors.append('invalid UTF-8')
                return path.read_bytes()  # Grade the exact edit for new faults.

        files = {}
        try:
            if not work.is_dir() or work.is_symlink():
                errors.append('missing checkout')
            else:
                files = hosted_check.sources(work, ('.cjs', '.js', '.mjs'), read)
            grade = relay.grade(job['task'], files, case)
        except (FileExistsError, NotADirectoryError, IsADirectoryError, RecursionError):
            errors.append('invalid checkout')
            grade = dict(failed=None, broken=None)
        return dict(exit=code, seconds=round(elapsed, 6), prompt=digest(prompt), errors=errors,
                    changed=files != {**case['base'], **case['dirty']}, tested=ran_test,
                    hidden=None if grade['failed'] is None else case['checks'].keys().isdisjoint(grade['failed']),
                    solved=code == 0 and not errors and not any(grade.values()),
                    parts=SESSION.parts, **grade)

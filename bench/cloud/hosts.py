"""Linux adapters for the disposable, secret-free kernel only."""
import ctypes, errno, json, os, runpy, shutil, signal, subprocess, sys, tempfile, threading, unittest
from pathlib import Path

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
    if judge:
        top.chmod(0o755)
        for p in top.rglob('*'):
            if not p.is_symlink():
                p.chmod(0o755 if p.is_dir() else 0o644)
    else:
        for p in [top, *top.rglob('*')]:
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
    cmd = prefix(root, True) + [sys.executable, '-ISB', '-c', code + source]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.run(cmd, input=json.dumps(request).encode(), cwd=root, timeout=seconds,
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

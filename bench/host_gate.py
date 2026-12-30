"""Opt-in macOS probes for the installed gate. Only a loopback server plays the model."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from bench.activation_sandbox import run_host, sandbox
from bench.codex_local import ROOT, stream
from bench.pi_activation import answer, model

PROMPT = 'Say done for the gate fixture.'
REASON = 'nobody tested all changes together'
RESULTS = Path.home() / '.cache/forkwing-bench/data/next/host-gate'
# Hosts and the installed command write here, even in read-only mode.
NULL_DEVICE = '(allow file-write-data (literal "/dev/null"))'
# OpenCode picks a random port. This also lets it reach other local servers.
# Use a temporary home and a fake model. Check that the internet stays blocked.
LOCAL_SERVER = ('(allow network-bind network-inbound (local ip "localhost:*"))'
                '(allow network-outbound (remote ip "localhost:*"))')


def check_network(profile, project, env):
    """Require a sandbox denial, not a timeout or a missing route."""
    check = """import errno, socket, sys
with socket.socket() as out:
    out.settimeout(2)
    sys.exit(out.connect_ex(('192.0.2.1', 9)) != errno.EPERM)"""
    if run_host(profile, project, env, ['/usr/bin/python3', '-I', '-c', check], 5):
        raise RuntimeError('could not verify internet denial')


def review_terminal(fd):
    tty = os.ttyname(fd)
    if not re.fullmatch(r'/dev/tty[a-zA-Z0-9]*', tty):
        raise ValueError('unsupported review terminal')
    return ('(deny file-ioctl (subpath "/dev"))'
            f'(allow file-write* file-ioctl (literal "/dev/tty") (literal "{tty}"))')


def codex_checks(home, project, profile, env):
    """Check the probe's shell separately. Never run or approve a hook here."""
    checks = [
        ('home', '[ "$HOME" = "$CODEX_HOME" ] && [ "$PWD" = "$HOME/test project" ]'),
        ('dev-null', 'true >/dev/null'),
        ('python3', 'command -v python3 >/dev/null'),
        ('git', 'command -v git >/dev/null'),
        ('git-root', '[ "$(git rev-parse --show-toplevel)" = "$PWD" ]'),
        ('python-isolated', "python3 -I -c 'import hashlib, pathlib'"),
        ('git-write', """python3 -I -c 'import tempfile; tempfile.TemporaryFile(dir=".git").close()'"""),
    ]
    command = '\n'.join(f'({check}) || exit {i}' for i, (_, check) in enumerate(checks, 1))
    run = run_host(profile, project, env, ['/bin/sh', '-lc', command], 10, capture=True)
    code = run.returncode
    result = dict(shell_exit=code, shell_error=diagnostics(run.stderr))
    if code:
        result['failed_check'] = checks[code - 1][0] if 1 <= code <= len(checks) else 'shell'
    try:
        import tomllib
    except ImportError:  # Python before 3.11
        return result
    config = tomllib.loads((home / 'config.toml').read_text())
    state = config.get('hooks', {}).get('state', {})
    key = f'{project}/.codex/hooks.json:stop:0:0'
    result['project_trusted'] = config.get('projects', {}).get(str(project), {}).get('trust_level') == 'trusted'
    result['hook_hash_saved'] = bool(state.get(key, {}).get('trusted_hash'))
    return result


def codex_stops(err):
    """Only keep the event labels printed by codex exec, never the hook text."""
    plain = re.sub(rb'\x1b\[[0-9;?]*[a-zA-Z]', b'', err)
    return [status.decode() or 'Started' for status in re.findall(
        rb'(?m)^hook: Stop(?: (Completed|Blocked|Failed|Stopped))?\r?$', plain)]


def diagnostics(data):
    """Keep only fixed labels. Host output can contain paths and session data."""
    text = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', data.decode(errors='replace'))
    # Codex warns about our made-up model in every case.
    text = text.replace('Model metadata for `fixture` not found.', '')
    patterns = {
        'gate': r'forkwing:|forkwing\.js|check\.py|--gate|nobody tested',
        'missing': r'enoent|not found|no such file|cannot find|could not find|unavailable',
        'failure': r'\berror\b|failed|traceback|exception|denied|timed? out|panic',
        'dependency': r'\bpython3?\b|\bgit\b',
    }
    return [label for label, pattern in patterns.items() if re.search(pattern, text, re.I)]


def output_digest(out, err):
    # The Codex session ID changes on every call.
    err = re.sub(rb'(?m)^session id: [0-9a-f-]{36}$', b'session id: ...', err)
    return hashlib.sha256(out + b'\0' + err).hexdigest()


def record(args, **row):
    line = json.dumps(dict(host=args.host, **row))
    print(line, flush=True)
    with args.log.open('a') as out:
        print(line, file=out)


def command(host, binary, cli, home, port):
    url = f'http://127.0.0.1:{port}/v1'
    if host == 'pi':
        provider = dict(baseUrl=url, api='openai-completions', apiKey='none', models=[dict(id='fixture')])
        (home / 'models.json').write_text(json.dumps(dict(providers=dict(fixture=provider))))
        return [binary, cli, '--print', '--offline', '--no-session', '--agent-dir', home,
                '--model', 'fixture/fixture', '--approve', PROMPT]
    if host == 'opencode':
        config = home / '.config/opencode'
        config.mkdir(parents=True, exist_ok=True)
        provider = dict(name='Fixture', env=['FIXTURE_KEY'], settings=dict(baseURL=url),
                        models=dict(fixture=dict(name='Fixture')))
        (config / 'opencode.json').write_text(json.dumps(dict(providers=dict(fixture=provider))))
        return [binary, 'run', '--standalone', '--title', 'Fixture', '--model', 'fixture/fixture', PROMPT]
    (home / 'config.toml').write_text(f"""
model = "fixture"
model_provider = "fixture"
[model_providers.fixture]
name = "Loopback"
base_url = "{url}"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
""")
    return [binary, 'exec', '--ephemeral', '--sandbox', 'read-only', PROMPT]


def probe(args, cases):
    with tempfile.TemporaryDirectory(prefix='fw-gate-') as name:
        home = Path(name).resolve()
        project = home / 'test project'
        project.mkdir()
        path = home / 'bin'
        path.mkdir()
        (home / 'tmp').mkdir()
        env = dict(HOME=str(home), TMPDIR=str(home / 'tmp'), CODEX_HOME=str(home), PI_OFFLINE='1',
                   PATH='/usr/bin:/bin', GIT_CONFIG_NOSYSTEM='1', FIXTURE_KEY='none',
                   OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_MODELS_FETCH='true',
                   HTTPS_PROXY='http://127.0.0.1:1', HTTP_PROXY='http://127.0.0.1:1', NO_PROXY='127.0.0.1')
        subprocess.run(['git', 'init', '-q'], cwd=project, env=env, check=True)
        subprocess.run(['node', ROOT / 'bin/forkwing.mjs', '--agent', args.host, '--gate'],
                       cwd=project, check=True, stdout=subprocess.DEVNULL)
        folder = '.opencode' if args.host == 'opencode' else '.agents'
        check = project / folder / 'skills/forkwing/scripts/check.py'
        binary = args.binary.resolve()
        if str(binary).startswith('/Users/'):
            binary = Path(shutil.copy2(binary, path / binary.name))
        for tool in ('git', 'python3'):
            (path / tool).symlink_to('/usr/bin/' + tool)
        requests = []
        consumed = []

        def reply(seen):
            # Leave new work even after the gate has consumed the first report.
            if len(seen) == 2:
                consumed.append(not marker.exists())
                marker.write_text('""')
            return stream(len(seen), 'fixture', None) if args.host == 'codex' else answer(None)

        with model(requests, None, reply) as port:
            cmd = command(args.host, binary, args.cli, home, port)
            args.stage = 'sandbox preflight'
            profile = None if args.outer_sandbox else sandbox(home, port, project, env)
            if profile:
                profile += NULL_DEVICE
                if args.host == 'opencode':
                    profile += LOCAL_SERVER
            check_network(profile, project, env)

            def version(*command):
                result = run_host(profile, home, env, [*command, '--version'], 10, capture=True)
                match = re.search(rb'\d+\.\d+\.\d+\b', result.stdout)
                if result.returncode or not match:
                    raise RuntimeError('version check failed')
                return match[0].decode()

            args.stage = 'version'
            versions = dict(version=version(binary))
            if args.host == 'pi':
                versions = dict(node=versions['version'], version=version(binary, args.cli))
            record(args, **versions, cases=cases, fresh_home=True)
            if args.review:
                args.stage = 'review'
                print('''Codex will open a temporary Git project named "test project".
Review the project before trusting it. Type /hooks and press Enter.
Find the Stop hook from .codex/hooks.json. Check that it verifies the Git root
and runs .agents/skills/forkwing/scripts/check.py --gate with Python.
Approve it only if you trust the command. Do not send a prompt.
Type /quit and press Enter. Five checks will run automatically with a local fake model.''', flush=True)
                start = [binary, '--no-daemon', '--no-alt-screen']
                if profile:
                    start = ['/usr/bin/sandbox-exec', '-p', profile + review_terminal(0), *start]
                subprocess.run(start, cwd=project, env=dict(env, TERM=os.getenv('TERM', 'xterm-256color')), check=True)
                if requests:
                    raise RuntimeError('unexpected model request during review')
            limited = dict(env, PATH=str(path))
            if args.host == 'codex':
                # A login shell can restore system paths on macOS.
                (home / '.profile').write_text('export PATH="$HOME/bin"\n')
                args.stage = 'Codex shell checks'
                checks = codex_checks(home, project, profile, limited)
                record(args, **checks)
                if checks['shell_exit']:
                    raise RuntimeError('failed shell check for ' + checks['failed_check'])
            failed = []
            baseline = None
            for case in cases:
                args.stage = case
                requests.clear()
                consumed.clear()
                # The simulated task runs before this single-session host starts.
                # A different launch must leave the original marker alone.
                owner = 'fixture-' + case
                marker = project / '.git/forkwing' / hashlib.sha256(owner.encode()).hexdigest()[:16] / '01.open'
                limited['FORKWING_SESSION_ID'] = 'another' if case == 'unrelated' else owner
                if case != 'empty':
                    subprocess.run(['python3', check, '--task', '01', 'true'], cwd=project,
                                   env=dict(env, FORKWING_SESSION_ID=owner),
                                   check=True, stdout=subprocess.DEVNULL, timeout=10)
                if args.host == 'pi' and case == 'untrusted':
                    cmd = ['--no-approve' if x == '--approve' else x for x in cmd]
                missing = case.removeprefix('no-')
                if missing in ('git', 'python3'):
                    (path / missing).unlink()
                try:
                    run = run_host(profile, project, limited, cmd, 15, capture=True)
                    code, out, err = run.returncode, run.stdout, run.stderr
                except subprocess.TimeoutExpired as exc:
                    code, out, err = 'timeout', exc.stdout or b'', exc.stderr or b''
                if missing in ('git', 'python3'):
                    (path / missing).symlink_to('/usr/bin/' + missing)
                notes = [REASON in json.dumps(r) for r in requests]
                expected = [False, True] if case in ('open', 'no-approval') else [False]
                alerts = diagnostics(out + b'\n' + err)
                digest = output_digest(out, err)
                if case == 'empty':
                    baseline = digest
                quiet = not alerts and digest == baseline
                ok = (code == 0 and notes == expected and consumed == [True] * (len(expected) - 1)
                      and marker.exists() == (case != 'empty') and (missing not in ('git', 'python3') or quiet))
                details = {}
                if args.host == 'codex':
                    stops = codex_stops(err)
                    details['stop_events'] = stops
                    wanted = ['Started', 'Completed'] if args.review else []
                    if case == 'open':
                        wanted = ['Started', 'Blocked', *wanted]
                    ok = ok and stops == wanted
                record(args, case=case, exit=code, reminders=notes, consumed=consumed, marker=marker.exists(),
                       stdout_bytes=len(out), stderr_bytes=len(err), diagnostics=alerts, output_sha256=digest,
                       passed=ok, **details)
                if args.review:
                    print(f"{case} {'passed' if ok else 'failed'}", flush=True)
                if not ok:
                    failed.append(case)
            if failed:
                args.stage = 'case checks'
                raise RuntimeError('unexpected gate result in ' + ', '.join(failed))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host', choices=['codex', 'opencode', 'pi'])
    parser.add_argument('binary', type=Path, nargs='?', help='native host binary or Node for Pi')
    parser.add_argument('--cli', type=Path, help='Pi cli.js')
    parser.add_argument('--outer-sandbox', action='store_true', help='use existing isolation instead of sandbox-exec')
    parser.add_argument('--review', action='store_true', help='open Codex for manual review in the temporary home')
    args = parser.parse_args()
    if args.review and args.host != 'codex':
        parser.error('--review needs Codex')
    if not args.binary and args.host == 'codex' and shutil.which('codex'):
        exe = Path(shutil.which('codex')).resolve()
        args.binary = next(exe.parents[1].glob('node_modules/@openai/codex-darwin-*/vendor/*/bin/codex'), exe)
    if not args.binary or args.host == 'pi' and not args.cli:
        parser.error('supply the native binary and, for Pi, --cli')
    cases = ['empty', 'unrelated', 'open', 'no-python3', 'no-git']
    if args.host == 'codex' and not args.review:
        cases = ['untrusted']
    if args.host == 'pi':
        cases.append('untrusted')
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    args.log = RESULTS / f'{stamp}-{args.host}.jsonl'
    args.stage = 'setup'
    record(args, review=args.review, outer_sandbox=args.outer_sandbox, started=stamp,
           probe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           gate_sha256=hashlib.sha256((ROOT / 'skills/forkwing/scripts/check.py').read_bytes()).hexdigest(),
           installer_sha256=hashlib.sha256((ROOT / 'bin/forkwing.mjs').read_bytes()).hexdigest())
    try:
        if args.host == 'opencode':
            probe(args, ['no-approval'])
        probe(args, cases)
    except BaseException as exc:
        record(args, completed=False, stage=args.stage, error=type(exc).__name__)
        if args.review:
            raise SystemExit(f'Codex review failed during {args.stage}. {exc if isinstance(exc, RuntimeError) else type(exc).__name__}') from None
        raise
    record(args, completed=True)
    if args.review:
        print('Codex passed all five checks.')

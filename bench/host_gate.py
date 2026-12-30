"""Opt-in macOS probes for the installed gate. Only a loopback server plays the model."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from bench.activation_sandbox import run_host, sandbox
from bench.codex_local import ROOT, stream
from bench.pi_activation import answer, model

PROMPT = 'Say done for the gate fixture.'
REASON = 'nobody tested all changes together'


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


def probe(args):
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
        marker = project / '.git/forkwing/01.open'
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
            profile = None if args.outer_sandbox else sandbox(home, port, project, env)
            if args.review:
                print('Review the temporary project and its Stop hook in /hooks. Exit without sending a prompt.', flush=True)
                start = [binary, '--no-daemon', '--no-alt-screen']
                if profile:
                    start = ['/usr/bin/sandbox-exec', '-p', profile, *start]
                subprocess.run(start, cwd=project, env=dict(env, TERM=os.getenv('TERM', 'xterm-256color')), check=True)
                if requests:
                    raise RuntimeError('unexpected model request during review')
            limited = dict(env, PATH=str(path))
            if args.host == 'codex':
                # A login shell can restore system paths on macOS.
                (home / '.profile').write_text('export PATH="$HOME/bin"\n')
            for case in args.cases:
                requests.clear()
                consumed.clear()
                if case != 'empty':
                    subprocess.run(['python3', check, '--task', '01', 'true'], cwd=project, env=env,
                                   check=True, stdout=subprocess.DEVNULL, timeout=10)
                if args.host == 'pi' and case == 'untrusted':
                    cmd = ['--no-approve' if x == '--approve' else x for x in cmd]
                missing = case.removeprefix('no-')
                if missing in ('git', 'python3'):
                    (path / missing).unlink()
                if profile:
                    code = run_host(profile, project, limited, cmd, 15)
                else:
                    code = subprocess.run(cmd, cwd=project, env=limited, stdin=subprocess.DEVNULL,
                                          capture_output=True, timeout=15).returncode
                if missing in ('git', 'python3'):
                    (path / missing).symlink_to('/usr/bin/' + missing)
                notes = [REASON in json.dumps(r) for r in requests]
                print(args.host, case, 'exit', code, 'reminder in requests', notes, 'marker', marker.exists(), flush=True)
                expected = [False, True] if case == 'open' else [False]
                if code or notes != expected or not all(consumed) or marker.exists() != (case != 'empty'):
                    raise RuntimeError('unexpected gate result')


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
    args.cases = ['empty', 'open', 'no-python3', 'no-git']
    if args.host == 'codex' and not args.review:
        args.cases = ['untrusted']
    if args.host == 'pi':
        args.cases.append('untrusted')
    probe(args)

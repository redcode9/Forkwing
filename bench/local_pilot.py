"""Run the exploratory five-arm pilot with a pinned local model. No paid calls.

Every arm gets the same prompt, tools, sampling and limits. Tokens come from the
model server and include workers, title calls and retries. Failed runs stay in.
"""
import argparse
import contextlib
import hashlib
import http.client
import json
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time

from bench.common_host import run
from bench.compare import matrix
from bench.isolated import evaluate
from bench.runner import digest, fixture
from bench.workflows import ROOT, check, inventory, main_request

MANIFEST = json.loads((ROOT / 'bench/manifests/local-pilot.json').read_text())
EDITS = {'edit', 'write', 'apply_patch'}


def prepare(request, task, rep):
    """Fix the sampling so that only the workflow differs between arms."""
    seed = int(hashlib.sha256(f'{task}:{rep}'.encode()).hexdigest()[:8], 16) % 2**31
    fixed = dict(request, model='local', temperature=MANIFEST['temperature'], seed=seed,
                 max_tokens=MANIFEST['output'])
    if request.get('stream'):
        fixed['stream_options'] = {'include_usage': True}
    return fixed


def chunks(body):
    """Yield the JSON objects of a streamed or plain answer."""
    lines = body.splitlines()
    if not any(line.startswith(b'data: ') for line in lines):
        lines = [b'data: ' + body]
    for line in lines:
        if line.startswith(b'data: ') and line != b'data: [DONE]':
            with contextlib.suppress(ValueError):
                yield json.loads(line[6:])


def usage(body):
    found = [c['usage'] for c in chunks(body) if isinstance(c, dict) and c.get('usage')]
    return (found[-1]['prompt_tokens'], found[-1]['completion_tokens']) if found else None


def tool_calls(body):
    calls = {}
    for chunk in chunks(body):
        for choice in chunk.get('choices', []):
            for part in (choice.get('delta') or choice.get('message') or {}).get('tool_calls') or []:
                entry = calls.setdefault(part.get('index', 0), ['', ''])
                entry[0] += part.get('function', {}).get('name') or ''
                entry[1] += part.get('function', {}).get('arguments') or ''
    return calls.values()


def conflicts(calls, project=''):
    """A conflict means that two sessions tried to edit the same file."""
    editors = {}
    for call in calls:
        for name, arguments in tool_calls(call.get('body', b'')):
            if name not in EDITS:
                continue
            try:
                path = json.loads(arguments)['filePath']
            except (ValueError, KeyError, TypeError):
                continue
            path = str(path).removeprefix(project).lstrip('/') if project else str(path)
            editors.setdefault(path, set()).add(call['session'])
    return any(len(sessions) > 1 for sessions in editors.values())


def record(row, outcome):
    """Reduce one run to publishable numbers. Prompts and answers are dropped."""
    counted = [usage(c['body']) if c.get('status') == 200 else None for c in row['calls']]
    complete = bool(counted) and None not in counted
    seconds = row['seconds']
    if row['exit'] == 'timeout':
        # Stopping the host takes a moment. That is not extra working time.
        outcome, seconds = 'timeout', min(seconds, MANIFEST['limits']['seconds'])
    elif row['exit'] != 0:
        outcome = 'host error'
    names = [name for c in row['calls'] for name, _ in tool_calls(c.get('body', b''))]
    return dict(success=outcome == 'passed', outcome=outcome, exit=row['exit'], seconds=seconds,
                tokens=sum(map(sum, counted)) if complete else None, tokens_complete=complete,
                prompt_tokens=sum(c[0] for c in counted) if complete else None,
                model_calls=len(counted), workers=len({c['session'] for c in row['calls'] if c.get('parent')}),
                conflict=conflicts(row['calls'], row['result'].get('project', '')),
                tools={n: names.count(n) for n in sorted(set(names))}, leftovers=row['leftovers'],
                extra_files=row['result']['extra'], critical=False, cost=None, cost_complete=False)


def verify(path, expected):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError('unexpected file: ' + path.name)


@contextlib.contextmanager
def model(server, weights):
    """Serve the pinned weights on loopback without outbound network access."""
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    key = secrets.token_hex(24)
    with tempfile.TemporaryDirectory(prefix='fw-model-') as name:
        home = Path(name).resolve()
        profile = (f'(version 1)(allow default)(deny network-outbound)(deny file-write*)'
                   f'(allow file-write* (subpath "{home}") (literal "/dev/null"))')
        command = [str(server), '--host', '127.0.0.1', '--port', str(port), '-m', str(weights),
                   '--alias', 'local', '--no-webui', '-ngl', '99', '-c', str(MANIFEST['context']),
                   '-np', '1', '-ctk', 'q8_0', '-ctv', 'q8_0', '-fa', 'on', '--offline', '--jinja']
        with (home / 'log').open('wb') as log, subprocess.Popen(
                ['/usr/bin/sandbox-exec', '-p', profile, *command], cwd=home, stdout=log, stderr=log,
                env={'HOME': str(home), 'TMPDIR': str(home), 'PATH': '/usr/bin:/bin',
                     'LLAMA_API_KEY': key}) as process:
            def ask(method, path, body=None):
                link = http.client.HTTPConnection('127.0.0.1', port, timeout=900)
                link.request(method, path, body, {'Authorization': 'Bearer ' + key,
                                                  'Content-Type': 'application/json'})
                answer = link.getresponse()
                return answer.status, answer.getheader('Content-Type'), answer.read()
            try:
                for _ in range(240):
                    if process.poll() is not None:
                        raise RuntimeError('model server exited: ' + (home / 'log').read_text()[-800:])
                    with contextlib.suppress(OSError):
                        if ask('GET', '/health')[0] == 200:
                            break
                    time.sleep(.5)
                else:
                    raise RuntimeError('model server not ready')
                yield ask
            finally:
                process.terminate()
                process.wait(30)


def candidate(base):
    def inspect(project):
        files = {}
        for path in base:
            target = project / path
            if target.is_file() and not target.is_symlink() and target.stat().st_size < 60000:
                files[path] = target.read_text(errors='replace')
        ignored = {'opencode.json', *base}
        extra = sorted(str(p.relative_to(project)) for p in project.rglob('*') if p.is_file()
                       and not {'.git', '.opencode', '__pycache__'} & set(p.relative_to(project).parts)
                       and str(p.relative_to(project)) not in ignored)
        return dict(files=files, extra=extra[:20], project=str(project))
    return inspect


def score(base, files, test):
    """Run the hidden check in a separate read-only sandbox."""
    if set(files) != set(base):
        return 'missing file'
    try:
        return evaluate(base, files, test)
    except (RuntimeError, subprocess.TimeoutExpired):
        # Code that cannot be imported is a failed change, not a failed harness.
        return 'broken code'


def trial(task, rep, arm, ask, args):
    case, hidden = fixture(task)
    limits = MANIFEST['limits']
    row = run(arm, case['prompt'], binary=args.opencode, rg=args.rg, files=case['base'],
              sources={'superpowers': args.superpowers, 'oh-my-opencode': args.oh_my_opencode},
              host_deps=args.host_deps, forward=lambda r: ask('POST', '/v1/chat/completions', json.dumps(prepare(r, task, rep))),
              model=dict(limit=dict(context=MANIFEST['context'], output=MANIFEST['output'])),
              limit=limits['calls'], timeout=limits['seconds'], inspect=candidate(case['base']))
    seen = inventory(main_request([c['request'] for c in row['calls'] if 'request' in c]))
    if check(arm, seen):
        raise RuntimeError(f'arm {arm} loaded an unexpected workflow: {check(arm, seen)}')
    return row, record(row, score(case['base'], row['result']['files'], hidden['check']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('opencode', 'rg', 'superpowers', 'oh-my-opencode', 'host-deps', 'server', 'weights', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--only', help='run a smoke test, for example minimal:A')
    args = parser.parse_args()
    verify(args.opencode, MANIFEST['host_digest'])
    verify(args.server, MANIFEST['server_digest'])
    verify(args.weights, MANIFEST['model_digest'])
    pin = MANIFEST['arms']['E']['revision']
    if subprocess.check_output(['git', 'diff', '--name-only', pin, '--', 'skills/forkwing'], cwd=ROOT):
        raise ValueError('the Forkwing skill differs from the pinned revision')
    rows = matrix(MANIFEST)
    if args.only:
        task, arms = args.only.split(':')
        rows = [[task, 0, arm] for arm in arms]
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = args.output / 'runs.jsonl'
    done = ({tuple(json.loads(x)[k] for k in ('task', 'rep', 'arm')) for x in target.read_text().splitlines()}
            if target.exists() else set())
    with target.open('a') as stream:
        for task, rep, arm in rows:
            if (task, rep, arm) in done:
                continue
            # A new server gives every run the same empty prompt cache.
            with model(args.server, args.weights) as ask:
                raw, row = trial(task, rep, arm, ask, args)
            row = dict(task=task, rep=rep, arm=arm, manifest=digest(MANIFEST), **row)
            # Keep the private transcript outside the published record.
            (args.output / f'{task}-{rep}-{arm}.json').write_text(json.dumps(dict(
                files=raw['result']['files'], calls=[dict(c, body=c.get('body', b'').decode(errors='replace'))
                                                     for c in raw['calls']])))
            print(json.dumps(row), file=stream, flush=True)
            print(task, rep, arm, row['outcome'], row['tokens'], row['seconds'], row['workers'], flush=True)


if __name__ == '__main__':
    main()

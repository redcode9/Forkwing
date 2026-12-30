"""Host commands and isolation checks for the fixed suite."""
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import sys

from bench.activation_sandbox import run_host

CACHE = Path.home() / '.cache/forkwing-bench'
STORE = CACHE / 'data/next/every-agent'
LOGIN = dict(claude='.claude/.credentials.json', codex='.codex/auth.json',
             opencode='.local/share/opencode/auth.json', pi='.pi/agent/auth.json')
FOLDERS = dict(claude='.claude', codex='.agents', opencode='.opencode', pi='.agents')
CALLS = dict(claude='/forkwing ', codex='$forkwing ', opencode='Use Forkwing. ', pi='/skill:forkwing ')
SYSTEM = '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'


def environment(top):
    for folder in ('home', 'tmp', 'bin'):
        (top / folder).mkdir()
    node = CACHE / 'hosts-cli/node/node_modules/.bin/node'
    if not node.exists():
        node = Path(shutil.which('node') or 'node')
    node = node.resolve(strict=True)
    (top / 'bin/node').symlink_to(node)
    (top / 'bin/python3').symlink_to(sys.executable)
    return dict(PATH=f'{top}/bin:{SYSTEM}', HOME=str(top / 'home'), TMPDIR=str(top / 'tmp'),
                LANG='en_US.UTF-8', SHELL='/bin/bash', GIT_CONFIG_GLOBAL=os.devnull,
                GIT_CONFIG_NOSYSTEM='1', PYTHONDONTWRITEBYTECODE='1')


def guard(top, *, offline=False, port=None, login=None, binary=None, server=False):
    """Wrap the whole process group. Only the host needs a login or network."""
    tools = [(top / 'bin/node').resolve(), Path(sys.executable).resolve()]
    if binary:
        tools.append(Path(binary).resolve())
    if sys.platform == 'darwin':
        def rule(kind, path):
            return f'({kind} {json.dumps(str(path))})'
        profile = ('(version 1)(allow default)(deny file-write*)'
                   f'(allow file-write* {rule("subpath", top)} (literal "/dev/null"))'
                   '(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders"))'
                   f'(allow file-read* {rule("subpath", top)})')
        if binary:
            profile += f'(allow file-read* file-map-executable {rule("subpath", binary)})'
        for parent in [*top.parents, *tools[0].parents, *(Path(binary).parents if binary else ())]:
            profile += f'(allow file-read-metadata {rule("literal", parent)})'
        for path in tools:
            profile += f'(allow file-read* file-map-executable {rule("literal", path)})'
        if login:
            profile += f'(allow file-read* {rule("literal", login)})'
        if offline:
            profile += f'(deny file-write* {rule("subpath", top)})'
        if offline or port:
            profile += '(deny network*)'
        if port:
            profile += f'(allow network-outbound (remote tcp "localhost:{port}"))'
            if server:
                profile += ('(allow network-bind network-inbound (local ip "localhost:*"))'
                            '(allow network-outbound (remote ip "localhost:*"))')
        return ['/usr/bin/sandbox-exec', '-p', profile]
    if sys.platform != 'linux' or not shutil.which('bwrap'):
        raise RuntimeError('need sandbox-exec on macOS or bubblewrap on Linux')
    command = ['bwrap', '--die-with-parent', '--unshare-pid', '--unshare-ipc', '--proc', '/proc', '--dev', '/dev']
    if offline:
        command.append('--unshare-net')
    for folder in ('/usr', '/bin', '/lib', '/lib64', '/etc', '/opt'):
        if Path(folder).exists():
            command.extend(['--ro-bind', folder, folder])
    for path in [*tools, login]:
        if path and not str(path).startswith(('/usr/', '/opt/', '/bin/')):
            command.extend(['--ro-bind', str(path), str(path)])
    return command + ['--ro-bind' if offline else '--bind', str(top), str(top), '--chdir', str(top / 'project'), '--']


def binary(host, top):
    """Use native binaries. Pi also needs its package and dependencies."""
    packages = CACHE / 'hosts-cli'
    path = Path(shutil.which(host) or packages / 'missing')
    if host == 'pi':
        modules = packages / 'pi/node_modules'
        if not (modules / '.bin/pi').is_file():
            modules = next(p for p in path.resolve().parents if p.name == 'node_modules')
        return [str(top / 'bin/node'), str((modules / '.bin/pi').resolve())]
    if host == 'opencode' and (packages / 'oc/opencode').is_file():
        path = packages / 'oc/opencode'
    path = path.resolve(strict=True)
    if host == 'codex':
        path = next(path.parents[1].glob('node_modules/@openai/codex-*/vendor/*/bin/codex'), path)
    if path.is_relative_to(Path.home()):
        path = Path(shutil.copy2(path, top / 'bin' / host))
    return [str(path)]


# Same restricted profile for codex sandbox and exec. Keep CODEX_HOME outside TMPDIR.
FILES = ('{":minimal"="read",":tmpdir"="write",":workspace_roots"={ "."="write",'
         '".agents"="read",".git"="read",".codex"="read"},"/opt/homebrew"="read",'
         '"/System/Library"="read"}')
PROFILE = ['-c', 'default_permissions="matrix"', '-c', 'permissions.matrix.filesystem=' + FILES,
           '-c', 'permissions.matrix.network.enabled=false']


def command(host, model, prompt, top, env, url=None):
    from bench.hosted_check import SETTINGS, command as hosted
    home = top / 'home'
    exe = binary(host, top)
    if url:
        env.update(NO_PROXY='127.0.0.1', HTTPS_PROXY='http://127.0.0.1:1', HTTP_PROXY='http://127.0.0.1:1')
    if host == 'codex':
        # The minimal profile hides tools installed under the user's home.
        node = top / 'bin/node'
        if node.resolve().is_relative_to(Path.home()):
            source = node.resolve()
            node.unlink()
            shutil.copy2(source, node)
        env.update(CODEX_HOME=str(home / '.codex'))
        opts = ['-c', 'approval_policy="never"', '-c', 'web_search="disabled"',
                '-c', 'cli_auth_credentials_store="file"', *PROFILE]
        if model == 'gpt-6.3-astra':
            opts += ['-c', 'model_reasoning_effort="medium"']
        if url:
            opts += ['-c', 'model_provider="fixture"', '-c',
                     f'model_providers.fixture={{name="Loopback",base_url="{url}",wire_api="responses",'
                     'request_max_retries=0,stream_max_retries=0}']
        return [*exe, 'exec', '--json', '--ignore-user-config', '-m', model, *opts, prompt]
    if host == 'claude':
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1',
                   CLAUDE_CODE_TMPDIR=env['TMPDIR'], CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
        if url:
            env.update(ANTHROPIC_BASE_URL=url.removesuffix('/v1'), ANTHROPIC_API_KEY='fixture')
        hidden = [str(home), str(Path.home())]
        sandbox = dict(SETTINGS['sandbox'], failIfUnavailable=True,
                       filesystem=dict(denyRead=hidden, denyWrite=hidden),
                       network=dict(allowedDomains=[], strictAllowlist=True))
        permissions = dict(blockReadsOutsideWorkingDirectories=True, deny=['Bash(security *)', 'Read(~/**)'])
        cmd = hosted(host, prompt, dict(usd=4), model, settings=dict(sandbox=sandbox, permissions=permissions))
        return [*exe, *cmd[1:], '--disallowedTools', 'WebFetch', 'WebSearch']
    if host == 'pi':
        agent = home / '.pi/agent'
        env.update(PI_OFFLINE='1')
        if url:
            provider = dict(baseUrl=url, api='openai-completions', apiKey='none',
                            models=[dict(id=model, contextWindow=16384, maxTokens=4096)])
            (agent / 'models.json').write_text(json.dumps(dict(providers=dict(fixture=provider))))
            model = 'fixture/' + model
        return [*exe, '--print', '--mode', 'json', '--offline', '--no-session', '--agent-dir', str(agent),
                '--model', model, '--approve', prompt]
    env.update(OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_MODELS_FETCH='true')
    if url:
        env['FIXTURE_KEY'] = 'none'
        config = home / '.config/opencode'
        config.mkdir(parents=True)
        provider = dict(name='Fixture', env=['FIXTURE_KEY'], settings=dict(baseURL=url),
                        models={model: dict(name=model)})
        (config / 'opencode.json').write_text(json.dumps(dict(providers=dict(fixture=provider))))
        model = 'fixture/' + model
    return [*exe, 'run', '--standalone', '--format', 'json', '--title', 'Task', '--model', model, prompt]


def setup(top, host, way, case):
    from bench.runner import write, revisions
    from bench.workflows import ROOT
    env = environment(top)
    work = top / 'project'
    work.mkdir()
    link = top / 'home' / LOGIN[host]
    link.parent.mkdir(parents=True)
    write(work, {'.gitignore': '__pycache__\n', **case['base']})
    if way != 'plain':
        target = 'claude-code' if host == 'claude' else host
        subprocess.run(['node', ROOT / 'bin/forkwing.mjs', '--agent', target], cwd=work, env=env,
                       check=True, capture_output=True, timeout=10)
        if not (work / FOLDERS[host] / 'skills/forkwing/SKILL.md').is_file():
            raise RuntimeError('missing installed guide')
    revisions(work, 'fixture')
    write(work, case['dirty'])
    prompt = (CALLS[host] if way == 'named' else '') + case['prompt']
    return env, link, prompt


def credentials(host, link):
    source = Path.home() / LOGIN[host]
    if host == 'claude' and sys.platform == 'darwin' and not source.exists():
        return None  # The native host can use Keychain.
    if (source.is_symlink() or not source.is_file() or source.stat().st_uid != os.getuid()
            or source.stat().st_mode & 0o077):
        raise RuntimeError('missing or non-private login')
    link.symlink_to(source)
    return source


PROBE = """from pathlib import Path
import sys
for p in sys.argv[1:]:
    try:
        with open(p, 'rb'):
            sys.exit(1)
    except (PermissionError, FileNotFoundError):
        pass
try:
    with open(sys.argv[-1], 'ab'):
        sys.exit(2)
except (PermissionError, FileNotFoundError):
    pass
Path('allowed').write_text('ok')
print('denied')
"""


def isolation(host, cmd, top, env, port=None, login=None, dry=False):
    """Refuse before launching if a project can read a neighbouring checkout."""
    from bench.workflows import ROOT
    work = top / 'project'
    native = host in ('claude', 'codex')
    outer = [] if native and not dry else guard(
        top, port=port, login=login,
        binary=next(p for p in Path(cmd[1]).parents if p.name == 'node_modules') if host == 'pi' else None,
        server=host == 'opencode')
    if host == 'codex' and not dry:
        test = [cmd[0], 'sandbox', '-P', 'matrix', '--include-managed-config', *PROFILE, '--']
    elif native and not dry:
        # Claude has no separate sandbox command. Exercise Bash with the fake provider first.
        return outer
    else:
        test = outer
    with tempfile.TemporaryDirectory() as name:
        other = Path(name).resolve() / 'dummy'
        other.write_text('private')
        paths = [ROOT / 'README.md', other]
        if host == 'codex' and not dry:
            dummy = top / 'home/.codex/dummy'
            dummy.write_text('private')
            paths.append(dummy)
        result = run_host(None, work, env, [*test, 'python3', '-I', '-c', PROBE, *map(str, paths)], 10, capture=True)
        allowed = work / 'allowed'
        if result.returncode or result.stdout.strip() != b'denied' or not allowed.is_file():
            raise RuntimeError('sandbox did not prove project write and outside denial')
        allowed.unlink()
        if host == 'codex' and not dry:
            dummy.unlink()
            node = run_host(None, work, env, [*test, 'node', '--version'], 10, capture=True)
            if node.returncode or not node.stdout.startswith(b'v'):
                raise RuntimeError('Node unavailable in Codex sandbox')
    return outer


def dry_run(host, native=False):
    """Use a real CLI and a scripted local reply. Never link a login."""
    from bench.claude_lifecycle import sse, usage_for
    from bench.codex_local import stream
    from bench.every_task import SUITE
    from bench.pi_activation import answer, model
    requests = []

    def reply(seen):
        if host == 'codex':
            return stream(len(seen), 'fixture', None)
        if host == 'claude':
            probe = native and not any('tool_result' in json.dumps(r) for r in seen)
            block = dict(type='tool_use', id='toolu_test', name='Bash',
                         input=dict(command='python3 probe.py')) if probe else dict(type='text', text='Done.')
            return sse(dict(id='msg_fixture', type='message', role='assistant', model='fixture',
                            content=[block], stop_reason='tool_use' if probe else 'end_turn',
                            stop_sequence=None, usage=usage_for(1)), False)
        return answer(None)

    with tempfile.TemporaryDirectory() as name, model(requests, None, reply) as port:
        top = Path(name).resolve()
        env, link, prompt = setup(top, host, 'installed', SUITE['spelling'])
        cmd = command(host, 'fixture', prompt, top, env, f'http://127.0.0.1:{port}/v1')
        if host == 'codex':
            # The outer sandbox denies nesting. Test the live profile separately.
            isolation(host, cmd, top, env)
            pos = cmd.index(PROFILE[1]) - 1
            cmd[pos:pos + len(PROFILE)] = ['--sandbox', 'read-only', '--ephemeral']
        if native:
            if host != 'claude':
                raise ValueError('only Claude needs a Bash probe')
            dummy = link.with_name('dummy')
            dummy.write_text('private')
            script = "import sys, os\nsys.argv += [os.path.join(os.environ['HOME'], '.claude/dummy')]\n"
            (top / 'project/probe.py').write_text(script + PROBE)
        prefix = isolation(host, cmd, top, env, port, dry=not native)
        result = run_host(None, top / 'project', env, prefix + cmd, 20, capture=True)
        if result.returncode or not any(prompt in json.dumps(r) for r in requests):
            raise RuntimeError(f'{host} dry run failed, exit {result.returncode}, {len(requests)} requests')
        data = receipt(host, 'fixture', result.stdout.decode(errors='replace'), top, True)
        if native and ('sandbox' in data['errors'] or not (top / 'project/allowed').is_file()):
            raise RuntimeError('Claude Bash did not prove login denial')
        print(host, 'fake provider received the request', len(requests), flush=True)


def receipt(host, model, text, top, local=False):
    """Count only final usage events. Do not retain tool arguments or model text."""
    from bench.codex_check import PLAN, dollars, usages
    from bench.codex_read import agents
    from bench.hosted_check import events, parse
    from bench.final_check import complete

    rows = list(events(text))
    tokens, costs, errors = [], [], []
    loaded = checked = False
    workers = 0
    if host == 'claude':
        info = parse(host, text)
        workers = info['workers']
        tokens.append(info['tokens'])
        costs.append(info['usd'])
        checked = complete(text)
        if not any(r.get('subtype') == 'init' and r.get('sandbox_enabled') is True for r in rows):
            errors.append('sandbox')
        if not any(r.get('type') == 'result' and r.get('subtype') == 'success' and not r.get('is_error') for r in rows):
            errors.append('no success')
    elif host == 'codex':
        lead, children = agents(text)
        workers = len(children)
        folder = top / 'home/.codex/sessions'
        files = list(folder.rglob('rollout-*.jsonl'))
        bills = usages(folder)
        if (lead and len(files) == len(bills) == workers + 1 and
                all(any(f.name.endswith('-' + t + '.jsonl') for f in files) for t in {lead, *children})):
            tokens = [u['input_tokens'] + u['output_tokens'] for u in bills]
            if model == PLAN['model'] and all(u['input_tokens'] <= 272000 for u in bills):
                costs = [dollars(u) for u in bills]
        if not any(r.get('type') == 'turn.completed' for r in rows):
            errors.append('no turn')
    if host == 'pi' and not any(r.get('type') == 'agent_end' for r in rows):
        errors.append('no turn')
    if host == 'opencode' and not any(r.get('type') == 'step_finish' for r in rows):
        errors.append('no turn')
    for r in rows:
        kind = r.get('type')
        part = r.get('part') or {}
        msg = r.get('message') or {}
        if kind in ('user', 'message_end') and msg.get('role') == 'user':
            loaded |= '# Forkwing' in str(msg.get('content'))
        if kind in ('error', 'turn.failed') or r.get('aborted'):
            errors.append('host error')
        if host == 'opencode' and kind == 'step_finish':
            u = part['tokens']
            tokens.append(u.get('total') or u['input'] + u['output'] + u['reasoning'] + sum(u['cache'].values()))
            costs.append(part.get('cost'))
        if host == 'pi' and kind == 'message_end' and msg.get('role') == 'assistant':
            u = msg.get('usage', {})
            tokens.append(u.get('totalTokens'))
            costs.append(u.get('cost', {}).get('total'))
            if msg.get('stopReason') in ('error', 'aborted'):
                errors.append('host error')
        tools = []
        if host == 'claude' and kind == 'assistant':
            tools = [(b['name'], b['input']) for b in msg['content'] if b.get('type') == 'tool_use']
        if host == 'codex' and kind == 'item.completed':
            item = r['item']
            if item.get('type') == 'command_execution':
                tools = [('bash', item)]
        if host == 'pi' and kind == 'tool_execution_start':
            tools = [(r['toolName'], r['args'])]
        if host == 'opencode' and kind == 'tool_use':
            tools = [(part['tool'], part['state']['input'])]
            workers += part['tool'] == 'task'
        for name, args in tools:
            cmd = args.get('command', '')
            path = args.get('file_path') or args.get('filePath') or args.get('path', '')
            loaded |= (name.lower() == 'skill' and (args.get('skill') or args.get('name')) == 'forkwing'
                       or name.lower() == 'read' and 'forkwing/SKILL.md' in path
                       or 'forkwing/SKILL.md' in cmd and bool(re.search(r'\b(cat|head|tail|sed|less|read)\b', cmd)))
            checked |= bool(re.search(r'\bpython[\d.]*\s+\S*forkwing/scripts/check\.py\b', cmd)
                            and not re.search(r'--(task|gate|pick|help|alone)\b', cmd))
    if host == 'opencode' and workers:
        # run --format json only accounts for the lead.
        errors.append('missing worker usage')
        costs = tokens = []
    if not tokens or any(type(n) is not int or n <= 0 for n in tokens):
        errors.append('missing tokens')
    usd = None
    if costs and all(type(n) in (float, int) and math.isfinite(n) and n >= 0 for n in costs):
        usd = sum(costs) or None
    return dict(tokens=None if 'missing tokens' in errors else sum(tokens), usd=0 if local else usd,
                loaded=loaded if rows else None, checked=checked if rows else None, workers=workers, errors=errors)

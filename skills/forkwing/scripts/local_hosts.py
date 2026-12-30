"""Find a local model and point one host process at the relay."""
import atexit
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import threading

PORTS = (8080, 11434, 1234)
CONTEXT = 16384
OUTPUT = 4096


def _base(url):
    match = re.fullmatch(r'http://(127\.0\.0\.1|localhost|\[::1\]):([0-9]{1,5})(?:/v1)?/?', url)
    if not match or not 1 <= int(match[2]) <= 65535:
        raise ValueError('Use a loopback URL such as http://127.0.0.1:8080')
    host = '[::1]' if match[1] == '[::1]' else '127.0.0.1'
    return f'http://{host}:{int(match[2])}'


def _catalog(base):
    # No proxies, redirects, credentials or model calls.
    conn = http.client.HTTPConnection(base[7:], timeout=1)
    timer = None
    try:
        conn.request('GET', '/v1/models', headers={'Connection': 'close'})
        # A socket timeout alone allows a server to drip bytes forever.
        sock = conn.sock

        def expire():
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        timer = threading.Timer(2, expire)
        timer.start()
        response = conn.getresponse()
        if response.status == 200:
            raw = response.read(1048577)
            if len(raw) <= 1048576 and response.length in (None, 0):
                rows = json.loads(raw)['data']
                if isinstance(rows, list):
                    return {row['id'] for row in rows if isinstance(row, dict)
                            and isinstance(row.get('id'), str) and row['id']}
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RecursionError):
        pass
    finally:
        if timer:
            timer.cancel()
        conn.close()
    return set()


def discover(upstream=None, model=None):
    """Return a single (server root, model ID) or tell the user how to choose."""
    bases = [_base(upstream)] if upstream is not None else [f'http://127.0.0.1:{p}' for p in PORTS]
    choices = [(base, name) for base in bases for name in sorted(_catalog(base))]
    if not choices:
        raise ValueError('No local model found. Start a server with /v1/models on port '
                         '8080, 11434 or 1234, or use --upstream http://127.0.0.1:PORT.')
    selected = [pair for pair in choices if model is None or pair[1] == model]
    if len(selected) == 1:
        return selected[0]
    menu = '\n'.join(f'{i}. {base} {json.dumps(name)}'
                     for i, (base, name) in enumerate(selected or choices, 1))
    if selected and sys.stdin.isatty():
        print(menu, '\nChoose a model number: ', end='', file=sys.stderr, flush=True)
        number = sys.stdin.readline().strip()
        if number in map(str, range(1, len(selected) + 1)):
            return selected[int(number) - 1]
    reason = 'Several matches.' if selected else 'Model not found.'
    raise ValueError(reason + ' Choose --upstream URL and --model NAME from this list.\n' + menu)


def _pi(url, model, args, env, home):
    provider = dict(baseUrl=url + '/v1', api='openai-completions', apiKey='local',
                    models=[dict(id=model, contextWindow=CONTEXT, maxTokens=OUTPUT)])
    (home / 'models.json').write_text(json.dumps(dict(providers=dict(forkwing=provider))))
    # Pi normally reserves 16384 tokens, the entire window here.
    compact = dict(reserveTokens=OUTPUT, keepRecentTokens=OUTPUT)
    (home / 'settings.json').write_text(json.dumps(dict(compaction=compact)))
    env['PI_OFFLINE'] = '1'
    return ['pi', '--offline', '--agent-dir', str(home), '--no-session', '--no-mcp',
            '--provider', 'forkwing', '--model', model, *args]


def _claude(url, model, args, env, home):
    env.update(CLAUDE_CONFIG_DIR=str(home), ANTHROPIC_BASE_URL=url, ANTHROPIC_AUTH_TOKEN='local',
               ANTHROPIC_MODEL=model, ANTHROPIC_DEFAULT_HAIKU_MODEL=model,
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1', CLAUDE_CODE_DISABLE_AUTO_MEMORY='1',
               CLAUDE_CODE_DISABLE_TERMINAL_TITLE='1', ENABLE_TOOL_SEARCH='false',
               CLAUDE_CODE_MAX_CONTEXT_TOKENS=str(CONTEXT),
               CLAUDE_CODE_MAX_OUTPUT_TOKENS=str(OUTPUT), CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS='2048')
    return ['claude', '--strict-mcp-config', '--tools', 'Read,Glob,Grep,Edit,Write,Bash,Skill',
            '--model', model, *args]


def _codex(url, model, args, env, home):
    env['CODEX_HOME'] = str(home)
    provider = ('{name="Forkwing",base_url="' + url + '/v1",wire_api="responses",'
                'request_max_retries=0,stream_max_retries=0}')
    return ['codex', '-m', model, '-c', 'model_provider="forkwing"',
            '-c', 'model_providers.forkwing=' + provider, '-c', f'model_context_window={CONTEXT}',
            '-c', 'web_search="disabled"', '-c', 'features.multi_agent=false',
            '-c', 'features.image_generation=false', '-c', 'check_for_update_on_startup=false', *args]


def _opencode(url, model, args, env, home):
    for name in ('CONFIG', 'CACHE', 'DATA', 'STATE'):
        env[f'XDG_{name}_HOME'] = str(home / name.lower())
    env.update(OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_MODELS_FETCH='true',
               OPENCODE_DISABLE_FREE_MODELS='true')
    try:
        version = subprocess.run(['opencode', '--version'], env=env, capture_output=True,
                                 text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError('Could not run opencode --version. Check OpenCode on PATH.') from error
    run = args[:1] == ['run']
    name = 'forkwing/' + model
    limits = dict(context=CONTEXT, output=OUTPUT)
    if re.match(r'(?:opencode )?v?1\.', version):
        provider = dict(npm='@ai-sdk/openai-compatible', name='Forkwing',
                        options=dict(baseURL=url + '/v1', apiKey='local'),
                        models={model: dict(name=model, limit=limits)})
        config = dict(model=name, small_model=name, enabled_providers=['forkwing'],
                      provider=dict(forkwing=provider),
                      permission=dict(task='deny', websearch='deny', webfetch='deny'),
                      agent={a: dict(disable=True) for a in ('title', 'summary')})
        options = ['--pure', '--model', name]
    elif re.match(r'(?:opencode )?v?2\.', version):
        env['FORKWING_LOCAL_KEY'] = 'local'
        provider = dict(name='Forkwing', env=['FORKWING_LOCAL_KEY'], settings=dict(baseURL=url + '/v1'),
                        models={model: dict(name=model, limit=limits)})
        config = dict(model=name, providers=dict(forkwing=provider),
                      permissions=[dict(action=a, resource='*', effect='deny')
                                   for a in ('subagent', 'websearch', 'webfetch')],
                      agents={a: dict(disabled=True) for a in ('title', 'summary')})
        # The v2 terminal reads the model from config. Only run takes --model.
        options = ['--standalone'] + (['--model', name] if run else [])
    else:
        raise ValueError('Expected OpenCode 1 or 2 on PATH.')
    env['OPENCODE_CONFIG_CONTENT'] = json.dumps(config)
    if run:
        if not any(a == '--title' or a.startswith('--title=') for a in args):
            options.extend(['--title', 'Local'])
        return ['opencode', 'run', *options, *args[1:]]
    return ['opencode', *options, *args]


HOSTS = dict(pi=_pi, claude=_claude, codex=_codex, opencode=_opencode)


def launch(host, url, model, args):
    """The calling process owns the temporary settings until it exits."""
    url = _base(url)
    if host not in HOSTS:
        raise ValueError('Choose pi, claude, codex or opencode.')
    # OpenCode expands {env:...} and {file:...} in config strings.
    if not isinstance(model, str) or not re.fullmatch(r'[\w./][\w./:@+ -]{0,511}', model):
        raise ValueError('Use a simple model ID or set a short alias on your server.')
    env = {k: v for k, v in os.environ.items() if not k.startswith(
        ('ANTHROPIC_', 'CLAUDE_CODE_USE_', 'CLAUDE_CODE_OAUTH_', 'OPENAI_', 'OPENCODE_', 'CODEX_API_'))}
    env['NO_PROXY'] = env['no_proxy'] = 'localhost,127.0.0.1,::1'
    state = tempfile.TemporaryDirectory(prefix='forkwing-')
    atexit.register(state.cleanup)
    return HOSTS[host](url, model, list(args), env, Path(state.name)), env

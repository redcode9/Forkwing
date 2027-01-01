"""Relay a coding session to a model server on this computer."""
import argparse
from collections import deque
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import select
import shlex
import signal
import socket
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True  # an extra folder in the skill would block the next update

CHAT = '/v1/chat/completions'
MESSAGES = '/v1/messages'
RESPONSES = '/v1/responses'
PARTS = {'think', 'loop', 'slim', 'start', 'finish'}
DEFAULT_THINK = (1024, 256)
BAD_DATA = (ValueError, KeyError, TypeError, AttributeError, RecursionError)
NETWORK_ERRORS = (OSError, http.client.HTTPException)


def address(url):
    match = re.fullmatch(r'http://(localhost|127\.0\.0\.1|\[::1\]):([0-9]{1,5})(?:/v1)?/?', url)
    if not match or not 0 < int(match[2]) <= 65535:
        raise ValueError('Use http://127.0.0.1:PORT for a local model server.')
    return ('::1' if match[1] == '[::1]' else '127.0.0.1', int(match[2]))


def probe(upstream, path):
    conn = http.client.HTTPConnection(*upstream, timeout=1)
    try:
        conn.request('GET', path)
        with conn.getresponse() as reply:
            if reply.status == 200:
                data = json.loads(reply.read(2_000_000))
                return data if isinstance(data, dict) else {}
    except NETWORK_ERRORS + (ValueError, RecursionError):
        pass
    finally:
        conn.close()
    return {}


def engine(upstream, props=None):
    if props is None:
        props = probe(upstream, '/props')
    if props.keys() & {'model_path', 'chat_template_caps', 'default_generation_settings'}:
        return 'llama'
    if probe(upstream, '/api/version').get('version'):
        return 'ollama'
    models = probe(upstream, '/api/v1/models')
    return {m['key']: (m.get('capabilities') or {}).get('reasoning')
            for m in objects(models.get('models')) if m.get('key')}


def limits(value):
    if value == 'none':
        return None
    if not re.fullmatch(r'[0-9]+,[0-9]+', value):
        raise argparse.ArgumentTypeError('Use FIRST,LATER in tokens or none.')
    return tuple(map(int, value.split(',')))


def thinking(body, path, server, budget):
    """Keep any smaller limit the host set. Zero asks for thinking off."""
    if server == 'llama':
        params = body if path == CHAT else body.setdefault('extra_params', {})
        kwargs = dict(params.get('chat_template_kwargs', body.get('chat_template_kwargs', {})))
        native = body.get('thinking') or {}
        effort = (body.get('reasoning') or {}).get('effort') or body.get('reasoning_effort')
        if (native.get('type') == 'disabled' or kwargs.get('enable_thinking') is False
                or params.get('reasoning_effort', effort) in ('none', 'off')):
            budget = 0
        keys = 'reasoning_budget_tokens', 'thinking_budget_tokens'
        limits = [p.get(k) for p in (params, body) for k in keys]
        for limit in limits + [native.get('budget_tokens')]:
            if isinstance(limit, int) and 0 <= limit < budget:
                budget = limit
        params.update(chat_template_kwargs=dict(kwargs, enable_thinking=bool(budget)), thinking_budget_tokens=budget)
        if keys[0] in body or keys[0] in params:
            params[keys[0]] = budget
        params.setdefault('reasoning_budget_message', '')
        if not budget:
            params['reasoning_effort'] = 'none'
    elif server == 'ollama' and budget <= 64:
        if path == MESSAGES:
            body['thinking'] = {'type': 'disabled'}
        elif path == RESPONSES:
            body['think'] = False
        elif body.get('reasoning') is not None:
            body['reasoning']['effort'] = 'none'
        else:
            body['reasoning_effort'] = 'none'
    elif isinstance(server, dict) and path == RESPONSES:
        config = server.get(body.get('model')) or {}
        effort = 'low' if budget else 'off'
        current = (body.get('reasoning') or {}).get('effort', config.get('default'))
        if effort in config.get('allowed_options', ()) and current not in ('off', 'none'):
            body.setdefault('reasoning', {})['effort'] = effort


def text(content):
    return content if isinstance(content, str) else '\n'.join(b.get('text') or '' for b in objects(content))


def objects(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def messages(body):
    items = body.get('input', body.get('messages'))
    return [dict(role='user', content=items)] if isinstance(items, str) else objects(items)


def repair(items, path, no_vision):
    # Keep requests readable even with all steps off.
    changed = False
    for item in objects(items):
        for block in objects(item.get('content', item.get('output'))):
            kind = block.get('type')
            if kind == 'tool_result':
                changed |= repair([block], path, no_vision)
                continue
            if no_vision and kind in ('image', 'image_url', 'input_image'):
                value = 'This model cannot see images.'
            elif kind == 'tool_reference' and path == MESSAGES and item.get('type') == 'tool_result':
                name = block.get('tool_name')
                if not isinstance(name, str) or not name:
                    continue
                value = f"You can now call {name}."
            else:
                continue
            block.clear()
            block.update(type='input_text' if path == RESPONSES else 'text', text=value)
            changed = True
    return changed


NOTE = 'Automatic note from the computer, not from the user. '
NO_EDIT = (NOTE + 'No project file has changed yet. If the user asked for a change now, make it '
           'and run the tests. If they asked you to wait, plan or only answer, or something blocks '
           'you, change nothing and end with one short sentence.')


def results(item):
    if item.get('role') == 'tool':
        return [item.get('tool_call_id')]
    if item.get('type', '').endswith('_call_output'):
        return [item.get('call_id')]
    return [b.get('tool_use_id') for b in objects(item.get('content')) if b.get('type') == 'tool_result']


def tool_name(tool):
    return tool.get('function', tool).get('name', tool.get('type', '')).lower()


def planning(body, names, items):
    if names & {'exitplanmode', 'exit_plan_mode', 'plan_exit'}:
        return True
    for opts in (body, body.get('metadata') or {}):
        if any(opts.get(k) for k in ('plan_mode', 'planMode', 'read_only', 'readOnly')):
            return True
        modes = ('mode', 'permission_mode', 'permissionMode', 'agent', 'approvalMode', 'approval_mode')
        if any(opts.get(k) in ('plan', 'read_only', 'read-only') for k in modes):
            return True
    dev = '\n'.join(text(m.get('content')) for m in items if m.get('role') == 'developer')
    mode = re.findall(r'(?m)^<collaboration_mode># (?:Collaboration Mode: )?(\w+)', dev)
    access = re.findall(r'(?m)^<permissions instructions>[^<]*?`sandbox_mode` is `([^`]+)`', dev)
    return access[-1:] == ['read-only'] or mode[-1:] == ['Plan']


def can_edit(body, names):
    choice = body.get('tool_choice', 'auto')
    if isinstance(choice, dict):
        choice = tool_name(choice)
    edits = names & (EDIT | SHELL)
    return bool(edits) and choice in edits | {'auto', 'any', 'required'}


CHAR = r'''(?:[^;&|\s'"\\]|'[^']*'|"(?:[^"\\]|\\.)*"|\\.)'''
VALUE_OPTION = r'-(?:[pCu]|-(?:project|python|directory|package|with|group|extra|env-file|unset))(?= )'
TEST = re.compile(
    rf'(?:^|[;&|\n])\s*((?:cd +{CHAR}+ *&& *)?(?:(?:[a-zA-Z_]\w*={CHAR}*|'
    r'(?:env|npx|bunx|(?:uv|poetry|pipenv) run|(?:pnpm|npm|bundle) exec)'
    rf'(?: +(?:{VALUE_OPTION} +{CHAR}+|(?!{VALUE_OPTION})-[^\s;&|]+))*) +)*'
    r'(?:[\w./-]+/)?(?:python[\d.]*[ \t]+-m[ \t]+)?'
    r'(?:pytest|unittest|(?:npm|yarn|pnpm|bun)(?: run)? test|node --test|'
    r'vitest|jest|(?:cargo|go|swift|deno|dotnet|gradlew?|mvn|mix) test|make (?:check|test)|rspec|phpunit)'
    rf'(?=\s|$|[;&|<>])(?:[<>]&\d+|[ \t]|{CHAR})*)(?=$|[;&|\n])')
FAILED = re.compile(r'(?im)^\s*(?:FAILED\b|FAIL\b|error:|[1-9]\d* failed\b)|'
                    r'\b(?:exit(?:ed with)? (?:code|status)|process exited with code)'
                    r'[: =]+[1-9]|\b[1-9]\d* (?:tests? )?failed\b|(?:failures|errors)=[1-9]|'
                    r"""(?:exit_code|exitCode|returncode)["']?\s*:\s*[1-9]""")
EDIT = {'edit', 'write', 'multiedit', 'apply_patch', 'write_file', 'edit_file', 'notebookedit'}
SHELL = {'bash', 'shell', 'shell_command', 'exec_command', 'terminal'}
RUNNING = re.compile(r'(?:^Process running with session ID |"session_id":\s*)(\d+)', re.I | re.M)
EXIT = re.compile(r'(?:^Process exited with code |^exit code:\s*|"exit_code":\s*)(-?\d+)', re.I | re.M)


def record(turn, part, changed, name, cmd):
    result = text(part.get('output', part.get('content')))
    failed = bool(part.get('is_error') or FAILED.search(result))
    if name == 'write_stdin':
        if cmd != turn.running:
            return
    else:
        if changed and (name in SHELL or not failed):
            turn.edited = True
            if name in EDIT:
                turn.failed = turn.running = None
        if not cmd:
            return
        turn.command = cmd
    status = result.partition('\nOutput:')[0]
    if code := EXIT.search(status):
        turn.running, turn.failed = None, code[1] != '0'
    elif run := RUNNING.search(status):
        turn.running, turn.failed = run[1], None
    elif name != 'write_stdin':
        turn.running, turn.failed = None, failed


def checks(turn, items, changed):
    for item in items:
        for part in [item] + objects(item.get('tool_calls')) + objects(item.get('content')):
            key = part.get('tool_call_id') or part.get('tool_use_id') or part.get('call_id')
            if key in turn.pending:
                record(turn, part, changed, *turn.pending.pop(key))
                continue
            name = tool_name(part)
            key = key or part.get('id')
            if not key:
                continue
            if name in EDIT:
                turn.pending[key] = name, ''
            if name not in SHELL and name != 'write_stdin':
                continue
            call = part.get('function', part)
            args = call.get('arguments', call.get('input'))
            try:
                if isinstance(args, str):
                    args = json.loads(args)
                if name == 'write_stdin':
                    turn.pending[key] = name, str(args['session_id'])
                else:
                    cmd = args.get('command', args.get('cmd', ''))
                    if isinstance(cmd, list):
                        cmd = shlex.join(cmd)
                    tests = TEST.findall(cmd)
                    turn.pending[key] = name, tests[-1].strip() if tests else ''
            except BAD_DATA:
                continue


def events(reply, second=False):
    frame = bytearray()
    for line in reply:
        frame.extend(line)
        if line in (b'\r\n', b'\n'):
            yield bytes(frame)
            frame.clear()
    if frame and not second:
        yield bytes(frame)


def payload(frame):
    data = b'\n'.join(line[5:].lstrip() for line in frame.splitlines() if line.startswith(b'data:'))
    return json.loads(data) if data and data != b'[DONE]' else {}


class Answer:
    tool = end = cut = blocked = complete = False
    thought = said = ''
    checked = offset = sequence = 0
    id = None

    def __init__(self):
        self.calls = set()
        self.output = []

    def add(self, event, path):
        kind = event.get('type', '')
        self.blocked |= bool(event.get('error')) or kind in ('error', 'response.failed')
        self.offset = max(self.offset, event.get('output_index', event.get('index', -1)) + 1)
        if path == CHAT:
            self.id = self.id or event.get('id')
            for choice in event.get('choices') or []:
                part = choice.get('delta') or choice.get('message') or {}
                self.blocked |= bool(part.get('refusal'))
                calls = objects(part.get('tool_calls'))
                self.tool |= bool(calls or part.get('function_call'))
                self.calls.update(c['id'] for c in calls if c.get('id'))
                self.thought += part.get('reasoning_content') or part.get('reasoning') or ''
                self.said += text(part.get('content'))
                self.stop(choice.get('finish_reason'))
        elif path == MESSAGES:
            self.complete |= kind == 'message_stop'
            delta = event.get('delta') or {}
            for part in [delta, event.get('content_block') or {}] + objects(event.get('content')):
                kind = part.get('type')
                self.tool |= kind in ('tool_use', 'server_tool_use', 'input_json_delta')
                if kind == 'tool_use' and part.get('id'):
                    self.calls.add(part['id'])
                self.thought += part.get('thinking') or ''
                self.said += part.get('text') or ''
            self.stop(event.get('stop_reason') or delta.get('stop_reason'))
        else:
            self.responses(event, kind)

    def responses(self, event, kind):
        result = event.get('response', event)
        self.id = self.id or result.get('id')
        self.tool |= 'call' in kind
        self.blocked |= 'refusal' in kind
        if kind == 'response.completed':
            self.complete = self.end = True
            self.output = result.get('output') or self.output
            self.offset = max(self.offset, len(self.output))
        elif 'sequence_number' in event:
            self.sequence = event['sequence_number'] + 1
        if kind == 'response.output_item.done':
            self.output.append(event['item'])
        if kind.startswith('response.reasoning') and kind.endswith('text.delta'):
            self.thought += event['delta']
        if kind == 'response.output_text.delta':
            self.said += event['delta']
        if kind == 'response.output_text.done' and not self.said:
            self.said = event.get('text', '')
        self.stop(result.get('status'))
        for item in [event.get('item') or {}] + objects(result.get('output')):
            self.tool |= 'call' in item.get('type', '')
            if item.get('call_id'):
                self.calls.add(item['call_id'])
            if item.get('type') == 'message':
                content = item.get('content')
                self.blocked |= any(b.get('type') == 'refusal' for b in objects(content))
                if not kind or not self.said:
                    self.said += text(content)

    def stop(self, reason):
        called = reason in ('tool_calls', 'function_call', 'tool_use')
        self.end |= called or reason in ('stop', 'end_turn', 'completed')
        self.cut |= reason in ('length', 'max_tokens', 'incomplete')
        self.blocked |= (called and not self.tool) or reason in ('refusal', 'content_filter')

    def append(self, event):
        kind = event.get('type', '')
        if kind in ('message_start', 'response.created', 'response.in_progress'):
            return b''
        if self.id and ('choices' in event or 'response' in event):
            event.get('response', event)['id'] = self.id
        for choice in event.get('choices', []):
            delta = choice.get('delta', {})
            if delta.pop('role', None) and not any(delta.values()) and not choice.get('finish_reason'):
                return b''
        for key in ('index', 'output_index'):
            if key in event:
                event[key] += self.offset
        if 'sequence_number' in event:
            event['sequence_number'] = self.sequence
            self.sequence += 1
        if 'response' in event:
            result = event['response']
            result['output'] = self.output + (result.get('output') or [])
        prefix = f'event: {kind}\n' if kind else ''
        return f'{prefix}data: {json.dumps(event)}\n\n'.encode()

    def close(self, path):
        self.cut = True
        if path == CHAT:
            end = dict(index=0, delta={}, finish_reason='stop')
            return self.append(dict(choices=[end])) + b'data: [DONE]\n\n'
        if path == RESPONSES:
            return self.append(dict(type='response.completed', sequence_number=0,
                                    response=dict(status='completed')))
        end = self.append(dict(type='message_delta', delta=dict(stop_reason='end_turn')))
        if self.offset:
            end = self.append(dict(type='content_block_stop', index=-1)) + end
        return end + self.append(dict(type='message_stop'))

    def empty(self):
        value = self.said.strip()
        return not value or (value.startswith('<think>') and not value.partition('</think>')[2].strip())

    def stuck(self):
        if self.end or self.cut:
            if self.empty():
                return True
        elif len(self.thought) < self.checked + 96:
            return False
        self.checked = len(self.thought)
        tail = (self.said.strip() or self.thought)[-2500:].rstrip()
        return any(tail[-n:] * 4 == tail[-4*n:] for n in range(8, len(tail) // 4 + 1))


SKIP = {'node_modules', 'venv', 'dist', 'build', 'vendor', 'target', '__pycache__', 'coverage'}


def snapshot(root):
    files = {}
    pending = ['']
    while pending:
        folder = pending.pop()
        try:
            with os.scandir(root / folder) as entries:
                for entry in entries:
                    if entry.name.startswith('.') or entry.name in SKIP or entry.is_symlink():
                        continue
                    name = os.path.join(folder, entry.name)
                    if entry.is_dir():
                        pending.append(name)
                    elif entry.is_file():
                        stat = entry.stat()
                        files[name] = (stat.st_mtime_ns, stat.st_size)
                    if len(files) + len(pending) >= 3000:
                        return files
        except OSError:
            continue
    return files


def read(root, name, size, errors='ignore'):
    try:
        path = root / name
        if path.resolve() == path and path.is_file() and path.stat().st_nlink == 1:
            with path.open('rb') as f:
                return f.read(size).decode('utf-8', errors)
    except (OSError, RuntimeError, UnicodeDecodeError):
        pass
    return ''


def test_command(root, files):
    if 'package.json' in files:
        try:
            script = json.loads(read(root, 'package.json', 65536))['scripts']['test']
            if script and 'no test specified' not in script:
                return ('pnpm' if 'pnpm-lock.yaml' in files else 'yarn' if 'yarn.lock' in files else 'npm') + ' test'
        except BAD_DATA:
            pass
    if 'Makefile' in files and re.search('^test *:', read(root, 'Makefile', 65536), re.M):
        return 'make test'
    for name, cmd in [('go.mod', 'go test ./...'), ('Cargo.toml', 'cargo test'),
                      ('Package.swift', 'swift test'), ('pytest.ini', 'python3 -m pytest -q')]:
        if name in files:
            return cmd
    for name in sorted(files):
        if re.search(r'(^|/)(test_\w+|\w+_test)\.py$', name):
            code = read(root, name, 4000)
            if 'pytest' in code or re.search('^def test_', code, re.M):
                return 'python3 -m pytest -q'
            if 'unittest' in code:
                folder = os.path.dirname(name)
                if not folder or folder + '/__init__.py' in files:
                    return 'python3 -m unittest'
                if re.fullmatch(r'[\w/]+', folder):
                    return 'python3 -m unittest discover -s ' + folder
        if re.search(r'\.test\.[cm]?js$', name):
            return 'node --test'
    return ''


SOURCE = re.compile(r'\.(py|[cm]?[jt]sx?|go|rs|md|java|swift|css|html|c|h|cpp)$')


def matches(root, names, task):
    quoted = [s for _, s in re.findall(r"""(?<!\w)(["'`])(.{2,80}?)\1""", task)]
    common = 'please change update replace remove should function return class const import value heading'.split()
    words = [w for w in re.findall(r'\b[^\W\d]\w{2,79}\b', task)
             if (len(w) >= 5 or not w.isalpha()) and w.lower() not in common]
    if not quoted and not words:
        return ''
    sources = [n for n in names if SOURCE.search(n)]
    texts = {n: read(root, n, 16384, 'strict') for n in sources[:1000]}
    found = {}
    for word in list(dict.fromkeys(quoted + words))[:12]:
        pattern = re.compile(re.escape(word) if word in quoted else rf'\b{word}\b')
        hits = [(n, m.start()) for n, s in texts.items()
                if word in s and '\0' not in s and (m := pattern.search(s))]
        # Count each word once per file. Prefer literal quotes and rarer matches.
        if len(hits) <= 4:
            weight = (10 if word in quoted else 5) - len(hits)
            for name, pos in hits:
                found.setdefault(name, []).append((weight, pos))
    scores = {n: sum(w for w, _ in hits) for n, hits in found.items()}
    top = max(scores.values(), default=0)
    best = sorted(n for n in scores if scores[n] == top)
    if len(best) != 1 or len(sources) > 1000:  # Unread files may match too, so only name these.
        return 'Matches: ' + ', '.join(best[:3]) if best else ''
    name = best[0]
    pos = max(found[name])[1]
    before = '\n'.join(texts[name][:pos].split('\n')[-2:])[-240:]
    after = '\n'.join(texts[name][pos:].split('\n')[:2])[:400]
    return f'File {name}:\n{before}{after}'


def facts(root, files, task):
    names = sorted(n for n in files if re.fullmatch(r'[\w./-]+', n))
    mentions = {s.removeprefix('./').rstrip('.') for s in re.findall(r'[\w./-]+', task)}
    named = [n for n in names if n in mentions or os.path.basename(n) in mentions]
    cmd = test_command(root, files)
    info = f'Test command: {cmd}\n' if cmd else ''
    listing = ', '.join(named + sorted(set(names) - set(named)))
    if listing:
        info += 'Project files: ' + (listing if len(listing) <= 460 else listing[:456].rsplit(', ', 1)[0] + '...') + '\n'
    if not named:
        info += matches(root, names, task)
    for name in named:
        if len(info) > 1050 or not SOURCE.search(name):
            continue
        code = read(root, name, 1200)
        if code:
            info += f'File {name}:\n{code}\n'
    return info[:1196].rstrip()


def slim(body):
    # Claude changes this billing stamp on every request.
    for block in objects(body.get('system')):
        if block.get('type') == 'text':
            stamp = r'^x-anthropic-billing-header: (?:cc_\w+=[^;\n]+; *)+cch=\w+;'
            block['text'] = re.sub(stamp, '', block['text'])
    optional = {'websearch', 'web_search', 'webfetch', 'web_fetch', 'web_search_preview',
                'notebookedit', 'notebookread', 'browser', 'image_generation'}
    prompt = json.dumps({k: v for k, v in body.items() if k != 'tools'}).lower()
    if '://' not in prompt and '.ipynb' not in prompt:
        tools = [t for t in body['tools'] if tool_name(t) not in optional or tool_name(t) in prompt]
        body['tools'] = tools or body['tools']


class Turn:
    reminded = changed = edited = False
    seen = 0
    command = ''
    failed = running = None

    def __init__(self, key, root, task, parts, prior=()):
        self.key = key
        self.began = time.monotonic()
        self.calls = set()
        self.pending = {}
        if prior and 'finish' in parts:
            checks(self, prior, False)
            self.pending.clear()
            self.failed = self.running = None
        self.files = snapshot(root)
        self.info = facts(root, self.files, task) if 'start' in parts else ''

    def observe(self, files, history=None):
        changed = files != self.files
        if changed:
            self.files, self.changed = files, True
            if not self.running:
                self.edited, self.failed = False, None
        if history is not None:
            checks(self, history[self.seen:], changed)
            self.seen = len(history)

    def note(self, root, said, eligible):
        if self.running:
            return
        if self.changed:
            if not self.edited:
                return
            cmd = self.command or test_command(root, self.files)
            if cmd and self.failed is not False:
                why = 'the last test failed' if self.failed else 'no test ran since then'
                return (NOTE + f'Files changed, but {why}. Test command: `{cmd}`. '
                        'If the user allowed it, run it and repair what fails. '
                        'Otherwise end with one short sentence.')
        elif eligible and len(said) < 400 and not said.rstrip().endswith(('?', '？', '؟')):
            return NO_EDIT


class Relay(ThreadingHTTPServer):
    def __init__(self, upstream, port=0, model=None, project=None, without=(), seconds=0, think=DEFAULT_THINK):
        if upstream[0] not in ('127.0.0.1', '::1') or upstream == ('127.0.0.1', port):
            raise ValueError('Use a separate loopback port for the model.')
        self.upstream, self.model = upstream, model
        self.root = Path(project or '.').resolve()
        self.parts = PARTS.difference(without)
        self.think, self.seconds = think, seconds
        self.warned = False
        self.counts = dict(requests=0, tool_answers_kept=0, loops_stopped=0,
                           finishes=0, tools_removed=0, characters_added=0)
        self.turns = deque(maxlen=32)
        self.lock = threading.Lock()
        props = probe(upstream, '/props')
        modes = props.get('modalities')
        self.no_vision = isinstance(modes, dict) and modes.get('vision') is False
        self.engine = engine(upstream, props) if self.parts & {'think', 'loop'} else ''
        super().__init__(('127.0.0.1', port), Handler)

    @property
    def url(self):
        return 'http://127.0.0.1:' + str(self.server_port)

    def handle_error(self, request, client_address):
        pass  # Never print a request or a prompt.

    def count(self, **changes):
        with self.lock:
            for name, value in changes.items():
                self.counts[name] += value

    def limit(self, body, path, later):
        if self.think and 'think' in self.parts:
            with self.lock:
                if self.engine != 'llama' and not self.warned:
                    print('Forkwing cannot enforce a thinking token limit on this server.', file=sys.stderr)
                    self.warned = True
            thinking(body, path, self.engine, self.think[later])


def disconnected(client):
    return bool(select.select([client], [], [], 0)[0] and not client.recv(1, socket.MSG_PEEK))


def cancel_on_close(client, upstream, done):
    while not done.wait(.2):
        try:
            if not disconnected(client):
                continue
        except OSError:
            pass
        try:
            upstream.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        return


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def prepare(self, path, body, items):
        server = self.server
        self.turn = None
        if not server.parts or not body.get('tools') or not items:
            return
        parts = server.parts
        server.limit(body, path, bool(results(items[-1])))
        context = r'(?s)(?:# AGENTS\.md instructions.*\n)?<environment_context>.*</environment_context>\s*'
        users = [i for i, m in enumerate(items) if m.get('role') == 'user' and not results(m)
                 and not (path == RESPONSES and re.fullmatch(context, text(m.get('content'))))]
        if 'slim' in parts:
            size = len(body['tools'])
            slim(body)
            server.count(tools_removed=size - len(body['tools']))
        if not users or not parts & {'start', 'finish'}:
            return
        index = users[-1]
        content = items[index].get('content', '')
        task = text(content).strip()
        names = {tool_name(t) for t in body['tools']}
        self.plan = planning(body, names, items)
        self.eligible = can_edit(body, names) and (len(users) == 1 or len(task) >= 40)
        headers = ('session-id', 'session_id', 'x-session-id', 'x-claude-code-session-id', 'x-opencode-session')
        session = next((self.headers[h] for h in headers if self.headers.get(h)),
                       (body.get('metadata') or {}).get('session_id'))
        key = path, session, body.get('model'), index, hash(task)
        history = items[index+1:]
        ids = {k for m in history for k in results(m)}
        with server.lock:
            # Only a returned call ID can link anonymous requests.
            turn = next((t for t in reversed(server.turns)
                         if t.key == key and (session or ids & t.calls)), None)
            if turn:
                server.turns.remove(turn)
                if 'finish' in parts and not turn.reminded:
                    turn.observe(snapshot(server.root), history)
            elif ids and not session:
                return  # No matching turn for an anonymous tool result.
            else:
                turn = Turn(key, server.root, task, parts, items[:index])
                turn.observe(turn.files, history)
            server.turns.append(turn)
            self.turn = turn
        if not turn.info:
            return
        kind = 'input_text' if path == RESPONSES else 'text'
        blocks = [dict(type=kind, text=content)] if isinstance(content, str) else content
        items[index]['content'] = [*blocks, dict(type=kind, text=turn.info)]
        if path == RESPONSES:
            body['input'] = items
        server.count(characters_added=len(turn.info))

    def remind(self, body, path, said):
        turn, server = self.turn, self.server
        with server.lock:
            if self.plan or turn.reminded:
                return
            turn.observe(snapshot(server.root))
            note = turn.note(server.root, said, self.eligible)
            if not note or (self.limit and time.monotonic() - turn.began >= .8 * self.limit):
                return
            turn.reminded = True
        server.count(finishes=1, characters_added=len(note))
        items = messages(body)
        if said and path == RESPONSES:
            block = dict(type='output_text', text=said, annotations=[])
            items.append(dict(type='message', role='assistant', status='completed', content=[block]))
        elif said:
            items.append(dict(role='assistant', content=said))
        items.append(dict(role='user', content=note))
        body['input' if path == RESPONSES else 'messages'] = items
        server.limit(body, path, True)
        return True

    def inspect_reply(self, reply, body, path, stream):
        server = self.server
        answer = Answer()
        pending = bytearray()
        second = self.tail is not None
        visible = False
        loop = 'loop' in server.parts
        finish = 'finish' in server.parts and self.turn
        retry = (loop or finish) and body.get('n', 1) == 1
        for frame in events(reply, second) if stream else [reply.read()]:
            before = len(answer.said)
            try:
                event = payload(frame) if stream else json.loads(frame)
                answer.add(event, path)
                if self.prefix and event:
                    frame = self.prefix.append(event)
            except BAD_DATA:
                answer.blocked = True
            pending.extend(frame)
            # Never send half a tool call from a retry.
            if second:
                if answer.blocked:
                    return
                if path == CHAT and frame.strip() in (b'data: [DONE]', b'data:[DONE]'):
                    answer.complete = True
                continue
            if (answer.tool or answer.blocked or len(pending) > 2_000_000 or
                    (stream and answer.end and len(answer.said) > before)):
                retry = False
            if not retry or (stream and answer.said.strip() and not answer.end):
                visible = True
                self.wfile.write(pending)
                pending.clear()
            elif loop and stream and reply.length is None and not (visible or answer.end or answer.cut):
                if answer.stuck():
                    pending.extend(answer.close(path))
                    break
        if second and (reply.length or answer.cut or not answer.end or (stream and not answer.complete)
                       or (not answer.tool and answer.empty())):
            return
        self.tail = pending
        if answer.tool:
            server.count(tool_answers_kept=1)
            if self.turn:
                with server.lock:
                    self.turn.calls.update(answer.calls)
        if second or not retry:
            return
        if loop and not visible and (answer.end or answer.cut) and answer.stuck():
            server.count(loops_stopped=1)
            thinking(body, path, server.engine, 0)
            return True
        if finish and answer.end and self.remind(body, path, answer.said):
            if visible:
                self.prefix = answer
            return True

    def forward(self, path, raw, body):
        for attempt in range(2):
            if disconnected(self.connection):
                return
            conn = http.client.HTTPConnection(*self.server.upstream, timeout=600)
            done = threading.Event()
            try:
                conn.request(self.command, path, raw, {'Content-Type': 'application/json'})
                threading.Thread(target=cancel_on_close, args=(self.connection, conn.sock, done),
                                 daemon=True).start()
                with conn.getresponse() as reply:
                    mime = reply.getheader('Content-Type', 'application/json')
                    stream = 'text/event-stream' in mime
                    if not attempt:
                        self.started = True
                        self.send_response(reply.status)
                        self.send_header('Content-Type', mime)
                        self.end_headers()
                        streaming = stream
                    elif reply.status != 200 or stream != streaming:
                        break
                    if body is None or reply.status != 200:
                        while data := reply.read1(65536):
                            self.wfile.write(data)
                        return
                    if not self.inspect_reply(reply, body, path, stream):
                        break
                    raw = json.dumps(body).encode()
            finally:
                done.set()
                conn.close()
        if self.tail is not None:
            self.wfile.write(self.tail)

    def do_GET(self):
        server, headers = self.server, self.headers
        self.prefix = self.tail = None
        self.started = False
        self.close_connection = True
        self.connection.settimeout(30)
        path = self.path.partition('?')[0]
        port = server.server_port
        if headers.get('Origin') or headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            return self.send_error(403)
        if path not in (('/v1/models',) if self.command == 'GET' else (CHAT, MESSAGES, RESPONSES)):
            return self.send_error(404)
        try:
            raw = body = None
            if self.command == 'POST':
                size = int(headers.get('Content-Length', 0))
                if not 0 < size <= 32_000_000 or headers.get('Transfer-Encoding'):
                    return self.send_error(400)
                raw = self.rfile.read(size)
                body = json.loads(raw)
                if not isinstance(body, dict):
                    return self.send_error(400)
                server.count(requests=1)
                timeout = headers.get('x-forkwing-timeout') or headers.get('x-stainless-timeout')
                self.limit = server.seconds or float(timeout or 0)
                keys = body.keys() & {'api_key', 'apiKey', 'authorization', 'x-api-key'}
                for key in keys:
                    del body[key]
                if server.model:
                    body['model'] = server.model
                items = messages(body)
                changed = (server.no_vision or path == MESSAGES) and repair(items, path, server.no_vision)
                self.prepare(path, body, items)
                if changed or keys or server.model or server.parts:
                    raw = json.dumps(body).encode()
            self.forward(path, raw, body)
        except NETWORK_ERRORS:
            if self.tail:
                self.wfile.write(self.tail)
            elif not self.started:
                self.send_error(502)
        except BAD_DATA:
            if not self.started:
                self.send_error(400)

    do_POST = do_GET


def run(server, command, env, seconds=None):
    child = None
    try:
        child = subprocess.Popen(command, env=env)
        return child.wait(seconds)
    except subprocess.TimeoutExpired:
        return 'timeout'
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def start(args, server, hosts, model, extra):
    if not args.tasks:
        return run(server, *hosts.launch(args.host, server.url, model, extra))
    import steps
    todo = steps.tasks(args.tasks)
    if not todo:
        raise ValueError('No task found in ' + ' '.join(map(str, args.tasks)))
    project = steps.Project(args.project)
    project.test = args.test or test_command(project.root, snapshot(project.root))
    os.environ['FORKWING_STEPS'] = '1'  # the sessions below must not start this again

    print('Do not change files in this folder while it runs.', flush=True)

    def ask(prompt):
        command = [*steps.HEADLESS[args.host], *extra, prompt]
        run(server, *hosts.launch(args.host, server.url, model, command), 60 * args.minutes)
    return steps.report(project, steps.work(project, todo, ask))


def main(argv):
    if argv == ['note']:  # an adapter asks whether a request needs the way for local models
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import steps
        print(steps.note(**json.load(sys.stdin)), end='')
        return 0
    parent = os.getppid()
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('serve', 'run'):
        add = modes.add_parser(mode).add_argument
        if mode == 'run':
            add('host', choices=['pi', 'opencode', 'claude', 'codex'])
            add('--tasks', type=Path, nargs='+', metavar='PATH', help='files, a folder or one list: one session for each task')
            add('--test', default='', help='test command of the project, used with --tasks')
            add('--minutes', type=float, default=15, help='time limit of a session, used with --tasks')
        add('--upstream', required=mode == 'serve')
        add('--port', type=int, default=0)
        add('--model')
        add('--think', type=limits, default=DEFAULT_THINK, metavar='FIRST,LATER',
            help='Thinking tokens before and after tools (default 1024,256), or none')
        add('--project', type=Path, default=Path.cwd())
        add('--timeout', type=float, default=os.getenv('FORKWING_LOCAL_TIMEOUT', '0'),
            help='Known time limit per turn in seconds')
        add('--without', default='', help=','.join(sorted(PARTS)))
    split = argv.index('--') if '--' in argv else len(argv)
    args = parser.parse_args(argv[:split])
    without = set(filter(None, args.without.split(',')))
    if without - PARTS or not 0 <= args.port <= 65535 or not args.project.is_dir():
        parser.error('Check --without, --port and --project.')
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, lambda *_: sys.exit(0))
    try:
        url, model = args.upstream, args.model
        if args.mode == 'run':
            if __package__:
                from . import local_hosts
            else:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import local_hosts
            url, model = local_hosts.discover(url, model)
        with Relay(address(url), args.port, model, args.project, without, args.timeout, args.think) as server:
            if args.mode == 'run':
                threading.Thread(target=server.serve_forever, args=(.1,), daemon=True).start()
                try:
                    return start(args, server, local_hosts, model, argv[split+1:])
                finally:
                    server.shutdown()
            print(json.dumps(dict(url=server.url, pid=os.getpid())), flush=True)
            server.timeout = .25
            try:
                while os.getppid() == parent:
                    server.handle_request()
            finally:
                print(json.dumps(server.counts), flush=True)
    except ValueError as error:
        parser.error(str(error))
    except (ImportError, OSError):
        parser.error('Cannot open the local port or start the host.')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""Relay a coding session to a model server on this computer."""
import argparse
from collections import OrderedDict
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import select
import signal
import socket
import subprocess
import sys
import threading
import time

CHAT = '/v1/chat/completions'
MESSAGES = '/v1/messages'
RESPONSES = '/v1/responses'
PARTS = {'think', 'loop', 'slim', 'start', 'finish'}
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
                if isinstance(data, dict):
                    return data
    except NETWORK_ERRORS + (ValueError, RecursionError):
        pass
    finally:
        conn.close()
    return {}


def engine(upstream):
    props = probe(upstream, '/props')
    if 'model_path' in props or 'chat_template_caps' in props or 'default_generation_settings' in props:
        return 'llama'
    if probe(upstream, '/api/version').get('version'):
        return 'ollama'
    return {entry.get('key'): (entry.get('capabilities') or {}).get('reasoning', {})
            for entry in objects(probe(upstream, '/api/v1/models').get('models')) if entry.get('key')}


def discover(url, model):
    for upstream in ([address(url)] if url else
                     [('127.0.0.1', p) for p in (8080, 11434, 1234, 8081)]):
        if url and model:
            return upstream, model
        data = probe(upstream, '/v1/models').get('data') or []
        for entry in data:
            name = entry.get('id') if isinstance(entry, dict) else None
            if isinstance(name, str) and name and (not model or name == model):
                return upstream, name
    raise ValueError('No matching model found. Give --upstream and --model.')


def thinking(body, path, server, budget):
    """A zero budget is a retry. Keep any smaller limit the host set."""
    if server == 'llama':
        # b13747 server-chat.cpp merges these last on both converted routes.
        params = body if path == CHAT else body.setdefault('extra_params', {})
        kwargs = dict(params.get('chat_template_kwargs', body.get('chat_template_kwargs', {})))
        native = body.get('thinking') or {}
        effort = (body.get('reasoning') or {}).get('effort') or body.get('reasoning_effort')
        if (native.get('type') == 'disabled' or kwargs.get('enable_thinking') is False
                or params.get('reasoning_effort', effort) in ('none', 'off')):
            budget = 0
        for limit in (native.get('budget_tokens'), params.get('reasoning_budget_tokens'),
                      params.get('thinking_budget_tokens'), body.get('reasoning_budget_tokens'),
                      body.get('thinking_budget_tokens')):
            if isinstance(limit, int) and limit >= 0:
                budget = min(limit, budget)
        kwargs['enable_thinking'] = bool(budget)
        params['chat_template_kwargs'] = kwargs
        params['thinking_budget_tokens'] = budget
        if 'reasoning_budget_tokens' in body or 'reasoning_budget_tokens' in params:
            params['reasoning_budget_tokens'] = budget
        params.setdefault('reasoning_budget_message', '')
        if not budget:
            params['reasoning_effort'] = 'none'
        return True
    elif server == 'ollama' and budget <= 64:
        # Ollama maps each of these to think=false on its own route.
        if path == MESSAGES:
            body['thinking'] = {'type': 'disabled'}
        elif path == RESPONSES:
            body['think'] = False
        elif body.get('reasoning') is not None:
            body['reasoning']['effort'] = 'none'
        else:
            body['reasoning_effort'] = 'none'
        return True
    elif isinstance(server, dict) and path == RESPONSES:
        # LM Studio publishes the allowed effort levels for each model.
        config = server.get(body.get('model')) or {}
        effort = 'low' if budget else 'off'
        current = (body.get('reasoning') or {}).get('effort', config.get('default'))
        if effort in config.get('allowed_options', ()) and current not in ('off', 'none'):
            body.setdefault('reasoning', {})['effort'] = effort
            return True
    return False


def text(content):
    if isinstance(content, str):
        return content
    return '\n'.join(b.get('text') or '' for b in objects(content))


def objects(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def messages(body):
    items = body.get('input', body.get('messages'))
    return [dict(role='user', content=items)] if isinstance(items, str) else objects(items)


def user_text(item):
    if item.get('role') == 'user':
        blocks = objects(item.get('content'))
        if not any(b.get('type') == 'tool_result' for b in blocks):
            return text(item.get('content')).strip()
    return ''


def wants_change(task):
    plain = re.sub(r'<system-reminder>.*?</system-reminder>', '', task, flags=re.S).strip().lower()
    if ('?' in plain or re.search(r"\b(?:do not|don't|never|no|without)\s+(?:make|write|edit|"
                                  r"chang\w*|modif\w*|touch|fix|implement|run|test)", plain)):
        return False
    if re.match(r'(?:what|when|where|why|how|can|could|would|should|is|does|explain|review|describe)\b', plain):
        return False
    return bool(re.search(r'(?:^|[.!:\n]\s*)(?:please\s+)?(?:fix|implement|add|make|write|create|build|change|'
                          r'update|edit|repair|replace|remove|delete|modify|refactor|rename|'
                          r'correct|support|extend|introduce|allow|prevent|resolve|handle|'
                          r'improve|complete|finish|patch|move|convert|adjust|ensure)\b', plain))


TEST = re.compile(r'(?:^|[;&|]\s*|\n)\s*(?:[\w./-]+/)?(?:python[\d.]*\s+-m\s+)?'
                  r'(?:pytest|unittest|(?:npm|yarn|pnpm|bun)(?: run)? test|node --test|'
                  r'(?:(?:npx|pnpm exec) )?(?:vitest|jest)|(?:cargo|go|swift|deno|dotnet|'
                  r'gradlew?|mvn|mix) test|make (?:check|test)|rspec|phpunit)\b')
FAILED = re.compile(r'(?im)^\s*(?:FAILED\b|FAIL\b|error:|[1-9]\d* failed\b)|'
                    r'\b(?:exit(?:ed with)? (?:code|status)|process exited with code)'
                    r'[: =]+[1-9]|\b[1-9]\d* (?:tests? )?failed\b|(?:failures|errors)=[1-9]|'
                    r"""(?:exit_code|exitCode|returncode)["']?\s*:\s*[1-9]""")
EDIT = {'edit', 'write', 'multiedit', 'apply_patch', 'write_file', 'edit_file', 'notebookedit'}


def actions(items):
    """Pair calls with actual tool results in the current turn."""
    calls = {}
    for item in items:
        for part in [item] + objects(item.get('tool_calls')) + objects(item.get('content')):
            kind = part.get('type')
            if kind in ('tool_use', 'function', 'function_call', 'custom_tool_call') or 'function' in part:
                call = part.get('function', part)
                args = call.get('arguments', call.get('input', {}))
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                cmd = args.get('command', args.get('cmd', '')) if isinstance(args, dict) else ''
                if isinstance(cmd, list):
                    cmd = ' '.join(map(str, cmd))
                calls[part.get('call_id') or part.get('id')] = (call.get('name', '').lower(), str(cmd))
            elif part.get('role') == 'tool' or kind in ('tool_result', 'function_call_output',
                                                       'custom_tool_call_output'):
                key = part.get('tool_call_id') or part.get('tool_use_id') or part.get('call_id')
                name, cmd = calls.get(key, ('', ''))
                result = text(part.get('output', part.get('content')))
                error = part.get('is_error') or FAILED.search(result)
                if name in EDIT and not error:
                    yield 'edit'
                elif name in ('bash', 'shell', 'shell_command', 'exec_command', 'terminal'):
                    if TEST.search(cmd):
                        yield 'failed' if error else 'passed'
                    elif not error and re.search(r'>>? *[\w./]|(?:^|\s)(?:sed -i|tee|mv|cp|rm|apply_patch)\b', cmd):
                        yield 'edit'


def fault(items, turn, root):
    history = list(actions(items))
    last = history[-1] if history else None
    if last == 'failed':
        return 'The last test run failed.'
    now = snapshot(root)
    files = turn.files
    changed = [p for p in files.keys() | now.keys() if files.get(p) != now.get(p)]
    if not changed and (turn.baseline or 'edit' not in history):
        return 'No project file has changed.'
    if changed and all(p.endswith(('.md', '.txt', '.rst')) for p in changed):
        return
    if last != 'passed':
        return 'No test ran after the last change.'


def follow_up(body, path, note):
    key = 'input' if path == RESPONSES else 'messages'
    body[key] = messages(body) + [dict(role='user', content=note)]


def events(reply):
    """Keep the original bytes, including comments and event boundaries."""
    if 'text/event-stream' not in reply.getheader('Content-Type', ''):
        yield reply.read()
        return
    frame = bytearray()
    for line in reply:
        frame.extend(line)
        if line in (b'\r\n', b'\n'):
            yield bytes(frame)
            frame.clear()
    if frame:
        yield bytes(frame)


def payload(frame):
    if frame.lstrip().startswith(b'{'):
        return json.loads(frame)
    data = b'\n'.join(line[5:].lstrip() for line in frame.splitlines() if line.startswith(b'data:'))
    return json.loads(data) if data and data != b'[DONE]' else {}


class Answer:
    """Only plain text and thought can be replaced. A tool call commits the stream."""
    def __init__(self):
        self.tool = self.end = self.cut = False
        self.thought = self.said = ''
        self.checked = 0

    def add(self, event):
        kind = event.get('type', '')
        if event.get('error') or kind in ('error', 'response.failed'):
            self.tool = True  # Pass errors through too.
        for choice in event.get('choices') or []:
            part = choice.get('delta') or choice.get('message') or {}
            self.tool |= bool(part.get('tool_calls') or part.get('function_call') or part.get('refusal'))
            self.thought += part.get('reasoning_content') or part.get('reasoning') or ''
            self.said += text(part.get('content'))
            self.stop(choice.get('finish_reason'))
        if kind.startswith('response.') or event.get('object') == 'response' or 'output' in event:
            if kind in ('response.reasoning_text.delta', 'response.reasoning_summary_text.delta'):
                self.thought += event['delta']
            if kind == 'response.output_text.delta':
                self.said += event['delta']
            result = event.get('response', event)
            self.stop(result.get('status'))
            if kind == 'response.completed':
                self.end = True
            for item in [event.get('item') or {}] + objects(result.get('output')):
                if item.get('type') == 'reasoning' and not self.thought:
                    self.thought = text(item.get('content') or item.get('summary'))
                if item.get('type') == 'message' and not self.said:
                    self.said = text(item.get('content'))
                self.tool |= 'call' in item.get('type', '')
            self.tool |= 'call' in kind or 'refusal' in kind
        else:
            delta = event.get('delta') or {}
            self.stop(event.get('stop_reason') or delta.get('stop_reason'))
            for part in [delta, event.get('content_block') or {}] + objects(event.get('content')):
                self.tool |= part.get('type') in ('tool_use', 'server_tool_use', 'input_json_delta')
                self.thought += part.get('thinking') or ''
                self.said += part.get('text') or ''

    def stop(self, reason):
        self.end |= reason in ('stop', 'end_turn', 'completed')
        self.cut |= reason in ('length', 'max_tokens', 'incomplete')
        self.tool |= reason in ('tool_calls', 'function_call', 'tool_use', 'refusal', 'content_filter')

    def stuck(self):
        if self.end or self.cut:
            if self.thought.strip() and not self.said.strip():
                return True
            if self.said.lstrip().startswith('<think>') and not self.said.partition('</think>')[2].strip():
                return True
        value = self.said or self.thought
        if not (self.end or self.cut) and len(value) < self.checked + 96:
            return False
        self.checked = len(value)
        words = re.findall(r'\w+', value[-2500:].lower())
        # Four copies of the same phrase in a row.
        return any(words[-n:] * 4 == words[-4*n:] for n in range(8, min(80, len(words)//4) + 1))


SKIP = {'node_modules', 'venv', 'dist', 'build', 'vendor', 'target', '__pycache__', 'coverage'}


def snapshot(root):
    """Bound the walk. Never descend into links or collect hidden files."""
    files = {}
    pending = ['']
    while pending and len(files) + len(pending) < 3000:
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
                        break
        except OSError:
            continue
    return files


def read(root, name, size):
    try:
        path = root / name
        if path.resolve() == path and path.is_file() and path.stat().st_nlink == 1:
            with path.open('rb') as f:
                return f.read(size).decode('utf-8', 'ignore')
    except (OSError, RuntimeError):
        pass
    return ''


def test_command(root, files):
    if 'package.json' in files:
        try:
            spec = json.loads(read(root, 'package.json', 65536))
            script = spec['scripts']['test']
            if script and 'no test specified' not in script:
                return ('pnpm' if 'pnpm-lock.yaml' in files else 'yarn' if 'yarn.lock' in files
                        else 'npm') + ' test'
        except (ValueError, KeyError, TypeError, RecursionError):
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


def facts(root, files, task):
    names = sorted(n for n in files if re.fullmatch(r'[\w./-]+', n))
    mentions = set(re.findall(r'[\w./-]+\.\w+', task))
    named = [n for n in names if n in mentions or os.path.basename(n) in mentions]
    command = test_command(root, files)
    info = 'Test command: ' + command + '\n' if command else ''
    listing = ', '.join(named + sorted(set(names).difference(named)))
    if listing:
        info += 'Project files: ' + (listing if len(listing) <= 460 else listing[:456].rsplit(', ', 1)[0] + '...') + '\n'
    for name in named:
        if len(info) > 1050 or not re.search(r'\.(py|[cm]?[jt]sx?|go|rs|md|java|swift|css|html|c|h|cpp)$', name):
            continue
        code = read(root, name, 1200)
        if code:
            info += 'File ' + name + ':\n' + code + '\n'
    return info[:1196].rstrip()


def add_facts(item, info):
    if not info:
        return
    content = item['content']
    if isinstance(content, str):
        item['content'] = content + '\n\n' + info
    else:
        for part in reversed(objects(content)):
            if part.get('type') in ('text', 'input_text'):
                part['text'] += '\n\n' + info
                break


def slim(body, items, task):
    """Keep unknown tools, explicit choices, calls and instructions."""
    # Claude changes this billing stamp on every request.
    changed = False
    for block in objects(body.get('system')):
        if block.get('type') == 'text':
            stamp = re.match(r'^x-anthropic-billing-header: (?:cc_\w+=[^;\n]+; *)+cch=\w+;', block['text'])
            if stamp:
                block['text'] = block['text'][stamp.end():]
                changed = True
    optional = {'websearch', 'web_search', 'webfetch', 'web_fetch', 'web_search_preview',
                'notebookedit', 'notebookread', 'browser', 'image_generation'}
    keep = set()
    for item in items + [body.get('tool_choice') or {}]:
        if isinstance(item, dict):
            for part in [item] + objects(item.get('tool_calls')) + objects(item.get('content')):
                keep.add(part.get('function', part).get('name'))
                keep.add(part.get('type', '').removesuffix('_call'))
    prompt = (task + str(body.get('system', '')) + str(body.get('instructions', '')) +
              ''.join(str(m.get('content')) for m in items if m.get('role') in ('system', 'developer')))
    if re.search(r'(?i)https?://|\b(web\w*|browse\w*|online|search|notebook\w*|image\w*|internet|'
                 r'fetch|research|ipynb)\b', task):
        return changed
    tools = []
    for tool in body['tools']:
        name = tool.get('function', tool).get('name', tool.get('type', ''))
        if name.lower() not in optional or name in keep or name.lower() in prompt.lower():
            tools.append(tool)
    if tools and len(tools) < len(body['tools']):
        body['tools'] = tools
        return True
    return changed


class Turn:
    def __init__(self, root, task, parts, baseline):
        self.began = time.monotonic()
        self.baseline = baseline
        self.reminded = False
        self.files = snapshot(root) if parts & {'start', 'finish'} else {}
        self.info = facts(root, self.files, task) if 'start' in parts else ''


class Relay(ThreadingHTTPServer):
    def __init__(self, upstream, port=0, model=None, project=None, without=(), seconds=0):
        if upstream[0] not in ('127.0.0.1', '::1'):
            raise ValueError('The model server must be on loopback.')
        if upstream == ('127.0.0.1', port):
            raise ValueError('The relay and model need different ports.')
        self.upstream = upstream
        self.model = model
        self.root = Path(project or '.').resolve()
        self.parts = PARTS.difference(without)
        self.seconds = seconds
        self.turns = OrderedDict()
        self.lock = threading.Lock()
        self.engine = engine(upstream) if self.parts & {'think', 'loop'} else ''
        super().__init__(('127.0.0.1', port), Handler)

    @property
    def url(self):
        return 'http://127.0.0.1:' + str(self.server_port)

    def handle_error(self, request, client_address):
        pass  # Never print a request or a prompt.

    def turn(self, key, task, baseline):
        with self.lock:
            if key not in self.turns:
                if len(self.turns) >= 32:
                    self.turns.popitem(last=False)
                self.turns[key] = Turn(self.root, task, self.parts, baseline)
            self.turns.move_to_end(key)
            return self.turns[key]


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

    def prepare(self, path, body):
        server = self.server
        changed = False
        for field in ('api_key', 'apiKey', 'authorization', 'x-api-key'):
            if field in body:
                del body[field]
                changed = True
        if server.model and server.model != body.get('model'):
            body['model'] = server.model
            changed = True
        items = messages(body)
        self.turn = None
        self.budget = 0
        parts = server.parts
        if 'think' in parts:
            after_tool = items and (items[-1].get('role') == 'tool' or
                                    items[-1].get('type', '').endswith('_call_output') or
                                    any(b.get('type') == 'tool_result' for b in objects(items[-1].get('content'))))
            self.budget = 64 if after_tool else 384
            changed |= thinking(body, path, server.engine, self.budget)
        if not body.get('tools') or not parts & {'finish', 'start', 'slim'}:
            return changed
        for index in reversed(range(len(items))):
            task = user_text(items[index])
            if task:
                break
        else:
            return changed
        if not wants_change(task):
            return changed
        if 'slim' in parts:
            changed |= slim(body, items, task)
        if not parts & {'start', 'finish'}:
            return changed
        session = (self.headers.get('session_id') or self.headers.get('x-session-id') or
                   self.headers.get('x-claude-code-session-id') or
                   self.headers.get('x-opencode-session') or body.get('prompt_cache_key') or
                   (body.get('metadata') or {}).get('user_id') or body.get('user'))
        key = hashlib.sha256(json.dumps([path, session, body.get('model'), index, task]).encode()).digest()
        turn = server.turn(key, task, index + 1 == len(items))
        if 'finish' in parts and not turn.reminded:
            self.turn = turn
            self.history = items[index+1:]
        add_facts(items[index], turn.info)
        if isinstance(body.get('input'), str):
            body['input'] = items[index]['content']
        return changed or bool(turn.info)

    def remind(self):
        if not self.turn:
            return
        note = fault(self.history, self.turn, self.server.root)
        if not note:
            return
        with self.server.lock:
            elapsed = time.monotonic() - self.turn.began
            if self.turn.reminded or (self.limit and elapsed >= .8 * self.limit):
                return
            self.turn.reminded = True
            return note

    def send(self, reply):
        self.started = True
        self.send_response(reply.status)
        self.send_header('Content-Type', reply.getheader('Content-Type', 'application/json'))
        self.send_header('Connection', 'close')
        self.end_headers()

    def inspect_reply(self, reply, body, path):
        # Wait only while a retry could replace the answer. Never splice two streams.
        answer = Answer()
        pending = bytearray()
        loop = 'loop' in self.server.parts
        for frame in events(reply):
            pending.extend(frame)
            try:
                answer.add(payload(frame))
            except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
                answer.tool = True
            if answer.tool or len(pending) > 2_000_000:
                self.send(reply)
                self.wfile.write(pending)
                return
            # Bound visible thought even when a template lacks a native limit.
            over = self.budget and not answer.said and len(answer.thought) > 6 * self.budget
            if loop and (over or answer.stuck()):
                if not thinking(body, path, self.server.engine, 0):
                    follow_up(body, path, 'Answer directly without further reasoning.')
                return 'retry'
        if answer.end and (note := self.remind()):
            follow_up(body, path, note)
            if 'think' in self.server.parts:
                thinking(body, path, self.server.engine, 64)
            return 'retry'
        self.send(reply)
        self.wfile.write(pending)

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
                    inspect = (body and not attempt and reply.status == 200 and
                               body.get('n', 1) == 1 and ('loop' in self.server.parts or self.turn))
                    if inspect:
                        if self.inspect_reply(reply, body, path):
                            raw = json.dumps(body).encode()
                            continue
                    else:
                        self.send(reply)
                    while data := reply.read1(65536):
                        self.wfile.write(data)
                    return
            finally:
                done.set()
                conn.close()

    def do_GET(self):
        self.started = False
        self.close_connection = True
        self.connection.settimeout(30)
        path = self.path.partition('?')[0]
        if (self.headers.get('Origin') or self.headers.get('Host') not in
                ('127.0.0.1:' + str(self.server.server_port), 'localhost:' + str(self.server.server_port))):
            return self.send_error(403)
        if path not in (('/v1/models',) if self.command == 'GET' else (CHAT, MESSAGES, RESPONSES)):
            return self.send_error(404)
        try:
            raw = body = None
            if self.command == 'POST':
                size = int(self.headers.get('Content-Length', 0))
                if not 0 < size <= 32_000_000 or self.headers.get('Transfer-Encoding'):
                    return self.send_error(400)
                raw = self.rfile.read(size)
                body = json.loads(raw)
                if not isinstance(body, dict):
                    return self.send_error(400)
                self.limit = self.server.seconds or float(self.headers.get('x-forkwing-timeout') or
                                                          self.headers.get('x-stainless-timeout') or 0)
                if self.prepare(path, body):
                    raw = json.dumps(body).encode()
            self.forward(path, raw, body)
        except NETWORK_ERRORS:
            if not self.started:
                self.send_error(502)
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            if not self.started:
                self.send_error(400)

    do_POST = do_GET


def run(server, host, model, args):
    if __package__:
        from .local_hosts import launch
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from local_hosts import launch
    command, env = launch(host, server.url, model, args)
    threading.Thread(target=server.serve_forever, args=(.1,), daemon=True).start()
    try:
        child = subprocess.Popen(command, env=env)
        try:
            return child.wait()
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
    finally:
        server.shutdown()


def main(argv):
    parent = os.getppid()
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('serve', 'run'):
        sub = modes.add_parser(mode)
        if mode == 'run':
            sub.add_argument('host', choices=['pi', 'opencode', 'claude', 'codex'])
        sub.add_argument('--upstream', required=mode == 'serve')
        sub.add_argument('--port', type=int, default=0)
        sub.add_argument('--model')
        sub.add_argument('--project', type=Path, default=Path.cwd())
        sub.add_argument('--timeout', type=float, default=os.getenv('FORKWING_LOCAL_TIMEOUT', '0'),
                         help='Known time limit per turn in seconds')
        sub.add_argument('--without', default='', help=','.join(sorted(PARTS)))
    split = argv.index('--') if '--' in argv else len(argv)
    options = parser.parse_args(argv[:split])
    without = set(filter(None, options.without.split(',')))
    if without - PARTS or not 0 <= options.port <= 65535 or not options.project.is_dir():
        parser.error('Check --without, --port and --project.')
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        model = options.model
        if options.mode == 'run':
            upstream, model = discover(options.upstream, model)
        else:
            upstream = address(options.upstream)
        with Relay(upstream, options.port, model, options.project, without, options.timeout) as server:
            if options.mode == 'run':
                return run(server, options.host, model, argv[split+1:])
            print(json.dumps(dict(url=server.url, pid=os.getpid())), flush=True)
            server.timeout = .25
            while os.getppid() == parent:
                server.handle_request()
    except ValueError as error:
        parser.error(str(error))
    except ImportError:
        parser.error('Missing local host adapter.')
    except OSError:
        parser.error('Cannot open the local port or start the host.')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))


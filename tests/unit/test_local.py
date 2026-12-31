"""Replay local server wire formats. No model or host is started."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

from skills.forkwing.scripts import local, local_hosts
from skills.forkwing.scripts.local import CHAT, MESSAGES, RESPONSES

WIRES = CHAT, MESSAGES, RESPONSES
MODELS = b'{"object":"list","data":[{"id":"small"}]}'
TOOLS = {
    CHAT: [
        {'choices': [{'delta': {'role': 'assistant'}, 'index': 0}]},
        {'choices': [{'delta': {'tool_calls': [{'index': 0, 'id': 'a', 'type': 'function',
                      'function': {'name': 'read', 'arguments': '{"path":'}}]}}]},
        {'choices': [{'delta': {'tool_calls': [{'index': 0, 'function': {'arguments': '"a.py"}'}}]},
                      'finish_reason': 'tool_calls'}]},
    ],
    MESSAGES: [
        {'type': 'message_start', 'message': {'role': 'assistant', 'content': []}},
        {'type': 'content_block_start', 'index': 0, 'content_block':
         {'type': 'tool_use', 'id': 'a', 'name': 'read', 'input': {}}},
        {'type': 'content_block_delta', 'index': 0, 'delta':
         {'type': 'input_json_delta', 'partial_json': '{"path":"a.py"}'}},
        {'type': 'message_delta', 'delta': {'stop_reason': 'tool_use'}},
        {'type': 'message_stop'},
    ],
    RESPONSES: [
        {'type': 'response.created', 'response': {'status': 'in_progress'}},
        {'type': 'response.output_item.added', 'item':
         {'type': 'function_call', 'call_id': 'a', 'name': 'read', 'arguments': ''}},
        {'type': 'response.function_call_arguments.delta', 'delta': '{"path":"a.py"}'},
        {'type': 'response.completed', 'response': {'status': 'completed'}},
    ],
}
PLAIN = {
    CHAT: {'choices': [{'message': {'tool_calls': [{'type': 'function', 'id': 'a', 'function':
           {'name': 'read', 'arguments': '{"path":"a.py"}'}}]}, 'finish_reason': 'tool_calls'}]},
    MESSAGES: {'type': 'message', 'content': [TOOLS[MESSAGES][1]['content_block']], 'stop_reason': 'tool_use'},
    RESPONSES: {'object': 'response', 'status': 'completed', 'output': [TOOLS[RESPONSES][1]['item']]},
}
STOP = {
    CHAT: {'choices': [{'finish_reason': 'stop', 'delta': {}}]},
    MESSAGES: {'type': 'message_delta', 'delta': {'stop_reason': 'end_turn'}},
    RESPONSES: {'type': 'response.completed', 'response': {'status': 'completed'}},
}
PLAIN_END = {
    CHAT: dict(choices=[dict(message=dict(content='Done'), finish_reason='stop')]),
    MESSAGES: dict(content=[dict(type='text', text='Done')], stop_reason='end_turn'),
    RESPONSES: dict(status='completed', output=[dict(type='message', content=[dict(type='output_text', text='Done')])]),
}


def stream(path, events):
    wire = b': ping\r\n\r\n'
    for event in events:
        if path != CHAT:
            wire += b'event: ' + event['type'].encode() + b'\r\n'
        wire += b'data: ' + json.dumps(event).encode() + b'\r\n\r\n'
    return wire + (b'data: [DONE]\n\n' if path == CHAT else b'')


def ended(path, *events):
    tail = [dict(type='message_stop')] if path == MESSAGES else []
    return stream(path, [*events, STOP[path], *tail])


def plain_text(path, value):
    return json.dumps(PLAIN_END[path]).replace('"Done"', json.dumps(value)).encode()


def request(path=CHAT, task='Fix a.py', extra=()):
    tools = [dict(name='read'), dict(name='edit')]
    if path == CHAT:
        tools = [dict(type='function', function=t) for t in tools]
    body = dict(model='small', tools=tools)
    body['input' if path == RESPONSES else 'messages'] = [dict(role='user', content=task), *extra]
    return body


def assistant(path, value):
    if path == RESPONSES:
        return dict(type='message', role='assistant', status='completed',
                    content=[dict(type='output_text', text=value, annotations=[])])
    return dict(role='assistant', content=value)


def codex(mode='workspace-write', plan=False):
    """Shortened Responses input and tool list from Codex CLI 0.180.0."""
    def message(role, *blocks):
        return dict(type='message', role=role, content=[dict(type='input_text', text=s) for s in blocks])

    rules = ['<permissions instructions>\nFilesystem sandboxing defines which files can be read or written. '
             f'`sandbox_mode` is `{mode}`: ...\n</permissions instructions>']
    if plan:
        rules.append('<collaboration_mode># Plan Mode (Conversational)\n...</collaboration_mode>')
    items = [message('developer', *rules),
             message('user', '# AGENTS.md instructions\n<INSTRUCTIONS>Use small patches.</INSTRUCTIONS>',
                     '<environment_context>\n  <shell>zsh</shell>\n</environment_context>'),
             message('user', 'Fix a.py')]
    tools = [dict(type='function', name=n) for n in ('exec_command', 'write_stdin', 'view_image', 'list_agent_models')]
    tools += [dict(type='namespace', name=n, tools=[]) for n in ('message_user', 'multi_agent_v1', 'goals')]
    return dict(model='fixture', input=items, stream=True, tools=tools, tool_choice='auto')


def codex_reply(item):
    response = dict(id='resp_1', model='fixture', output=[])
    return stream(RESPONSES, [
        dict(type='response.created', response=response),
        dict(type='response.output_item.done', output_index=0, item=item),
        dict(type='response.completed', response=dict(response, output=[item], status='completed'))])


def visible(path, value):
    return {
        CHAT: {'choices': [{'delta': {'content': value}}]},
        MESSAGES: {'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': value}},
        RESPONSES: {'type': 'response.output_text.delta', 'output_index': 0, 'delta': value},
    }[path]


def thought_frame(path, value):
    return {
        CHAT: {'choices': [{'delta': {'reasoning_content': value}}]},
        MESSAGES: {'type': 'content_block_delta', 'delta': {'type': 'thinking_delta', 'thinking': value}},
        RESPONSES: {'type': 'response.reasoning_text.delta', 'delta': value},
    }[path]


THOUGHT = {path: thought_frame(path, 'still thinking') for path in WIRES}


def result(path, key='a'):
    if path == MESSAGES:
        return dict(role='user', content=[dict(type='tool_result', tool_use_id=key, content='ok')])
    if path == RESPONSES:
        return dict(type='function_call_output', call_id=key, output='ok')
    return dict(role='tool', tool_call_id=key, content='ok')


def history(path, key, name, args, output):
    if path == MESSAGES:
        block = dict(type='tool_use', id=key, name=name, input=args)
        return [dict(role='assistant', content=[block]),
                dict(role='user', content=[dict(type='tool_result', tool_use_id=key, content=output)])]
    if path == RESPONSES:
        return [dict(type='function_call', call_id=key, name=name, arguments=json.dumps(args)),
                dict(type='function_call_output', call_id=key, output=output)]
    call = dict(type='function', id=key, function=dict(name=name, arguments=json.dumps(args)))
    return [dict(role='assistant', tool_calls=[call]), dict(role='tool', tool_call_id=key, content=output)]


def frames(data):
    return [json.loads(line[5:]) for line in data.splitlines() if line.startswith(b'data: {')]


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.respond(200, self.server.catalog.get(self.path, b'{}'))

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        self.server.calls.append((self.path, self.headers, raw))
        body = json.loads(raw)
        if self.path == RESPONSES and any(m.get('role') == 'assistant' and m.get('type') != 'message'
                                          for m in local.messages(body)):
            return self.respond(400, b"Cannot determine type of 'item'")
        answer = self.server.answer(self, body)
        if answer:
            self.respond(*answer)

    def respond(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8' if data.startswith(b':') else 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Facts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def facts(self, task):
        return local.facts(self.root, local.snapshot(self.root), task)

    def test_match_shows_nearby_lines(self):
        (self.root / 'page.html').write_text('unrelated\n' * 200 + '<header>\n<h1>Ordres</h1>\n</header>\n')
        (self.root / 'style.css').write_text('.heading { color: red }')
        info = self.facts('fix the word Ordres in the heading')
        self.assertIn('File page.html:', info)
        self.assertIn('<header>\n<h1>Ordres</h1>\n</header>', info)
        self.assertNotIn('color: red', info)
        self.assertLess(info.count('unrelated'), 4)

    def test_quoted_text_and_identifier_pick_best_file(self):
        (self.root / 'a.py').write_text('cart_id = "Go up"')
        (self.root / 'b.py').write_text('cart_id = 1\n' * 20)
        self.assertIn('File a.py:\ncart_id = "Go up"', self.facts('change "Go up" for cart_id'))

    def test_excerpt_centers_on_the_rare_word(self):
        (self.root / 'a.py').write_text('checkout = 1\n' * 20 + 'cart_id = 2')
        (self.root / 'b.py').write_text('checkout = 3')
        self.assertIn('cart_id = 2', self.facts('fix checkout for cart_id'))

    def test_short_identifier(self):
        (self.root / 'a.py').write_text('x_id = 3')
        self.assertIn('File a.py:\nx_id = 3', self.facts('fix x_id'))

    def test_tie_lists_at_most_three_without_code(self):
        for letter in 'dcba':
            (self.root / (letter + '.js')).write_text('const orderTotal = 42')
        hint = self.facts('fix orderTotal').splitlines()[1:]
        self.assertEqual(hint, ['Matches: a.js, b.js, c.js'])

    def test_no_match_or_common_word(self):
        for i in range(12):
            (self.root / f'f{i}.py').write_text('def validation(): return preOrdres')
        for task in ('fix Ordres', 'fix the validation', 'change the return value'):
            self.assertEqual(self.facts(task), self.facts(''))

    def test_named_file_wins(self):
        (self.root / 'view.py').write_text('title = 1')
        (self.root / 'other.py').write_text('title = "Ordres"')
        (self.root / 'Makefile').write_text('all:')
        for name in ('view.py', './view.py', 'Makefile'):
            self.assertEqual(self.facts('fix Ordres in ' + name), self.facts(name))

    def test_search_and_hint_are_bounded(self):
        (self.root / 'a.py').write_text('x' * 1500 + '\nOrdres\n' + 'y' * 1000000 + '\nOutOfReach')
        info = self.facts('fix Ordres')
        self.assertIn('Ordres', info)
        self.assertLessEqual(len(info), 1196)
        self.assertEqual(self.facts('fix OutOfReach'), self.facts(''))

    def test_skipped_files_and_links(self):
        hidden = self.root / '.hidden.py'
        hidden.write_text('Ordres')
        (self.root / 'link.py').symlink_to(hidden)
        os.link(hidden, self.root / 'hard.py')
        (self.root / 'vendor').mkdir()
        (self.root / 'vendor/view.py').write_text('Ordres')
        self.assertEqual(self.facts('fix Ordres'), self.facts(''))

    def test_bad_encoding_does_not_create_a_match(self):
        (self.root / 'bad.py').write_bytes(b'Ord\xffres')
        (self.root / 'binary.py').write_bytes(b'\xff\xfe Ordres')
        (self.root / 'good.py').write_text('Ordres')
        self.assertIn('File good.py:\nOrdres', self.facts('fix Ordres'))


class Local(unittest.TestCase):
    def start(self, server):
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, args=(.01,), daemon=True).start()
        return server

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.fake = self.start(ThreadingHTTPServer(('127.0.0.1', 0), Fake))
        self.fake.catalog = {'/props': b'{"model_path":"small","build_info":"b13747"}', '/v1/models': MODELS}
        self.fake.calls = []
        self.relay = self.start(local.Relay(self.fake.server_address, project=self.root))
        self.done = json.dumps({'choices': [{'message': {'content': 'Done'}, 'finish_reason': 'stop'}]}).encode()
        self.fake.answer = lambda *_: (200, self.done)

    def send(self, path, body=None, headers=None):
        conn = HTTPConnection(*self.relay.server_address, timeout=4)
        try:
            raw = json.dumps(body, indent=2).encode() if body is not None else None
            conn.request('GET' if body is None else 'POST', path, raw, headers or {})
            with conn.getresponse() as reply:
                return reply.status, reply.read()
        finally:
            conn.close()

    def last(self, n=-1):
        return json.loads(self.fake.calls[n][2])

    def unchanged(self, path, body, data):
        self.fake.calls.clear()
        self.fake.answer = lambda *_: (200, data)
        self.assertEqual(self.send(path, body), (200, data))
        self.assertEqual(len(self.fake.calls), 1)

    def begin_change(self, path, headers=None, before=()):
        self.fake.calls.clear()
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[path]).encode())
        self.send(path, request(path, extra=before), headers)
        with (self.root / 'a.py').open('a') as source:
            source.write('pass\n')
        self.fake.answer = lambda *_: (200, plain_text(path, 'Done'))

    def test_loop_uses_only_the_answer(self):
        for path in WIRES:
            second = stream(path, TOOLS[path])
            for task in ('Aspetta.', 'Bitte warten.', '请稍等', 'wait for my go-ahead', 'stop', ''):
                for first in (ended(path), ended(path, THOUGHT[path])):
                    with self.subTest(path=path, task=task, thought=first != ended(path)):
                        body = request(path, extra=[result(path), dict(role='user', content=task)])
                        body.update(metadata=dict(mode='plan'), tool_choice='none', tools=body['tools'][:1])
                        self.fake.calls.clear()
                        data = iter([first, second])
                        self.fake.answer = lambda *_: (200, next(data))
                        self.assertEqual(self.send(path, body), (200, second))
                        self.assertEqual(len(self.fake.calls), 2)
                        self.assertEqual(local.messages(self.last()), local.messages(body))
                        self.assertEqual(self.last().get('extra_params', self.last())['thinking_budget_tokens'], 0)

    def test_no_edit_note_keeps_the_request_and_leaves_the_choice_to_the_model(self):
        skill = Path(local.__file__).parents[1].joinpath('SKILL.md').read_text()
        for path in WIRES:
            for task, answer in [('Correggi il login.', 'Fatto.'), ('Benenne die Datei um.', 'Fertig.'),
                                 ('修复登录。', '已完成。'), ('Fix login. No code changes.', 'I will wait.'),
                                 ('Fix login. Pause before editing.', 'Waiting for approval.'),
                                 ('wait for my go-ahead', 'Understood.'),
                                 ('Write a summary of the diff in chat', 'Two lines changed.'),
                                 ('Fix login', 'Done. Tests require credentials.'),
                                 ('Fix login', 'I cannot make that change.'), ('Explain login', ''.join(map(str, range(200)))[:399])]:
                with self.subTest(path=path, task=task):
                    self.fake.calls.clear()
                    body = dict(request(path, task), instructions=skill)
                    self.fake.answer = lambda *_: (200, plain_text(path, answer))
                    self.send(path, body)
                    self.assertEqual(len(self.fake.calls), 2)
                    retry = self.last()
                    self.assertEqual(retry['instructions'], skill)
                    self.assertEqual(local.messages(retry)[:-2], local.messages(body))
                    self.assertEqual(local.messages(retry)[-2], assistant(path, answer))
                    note = local.messages(retry)[-1]['content']
                    for phrase in ('not from the user', 'If the user asked', 'wait', 'plan', 'blocks', 'change nothing'):
                        self.assertIn(phrase, note)
                    self.assertLessEqual(retry.get('extra_params', retry)['thinking_budget_tokens'], 256)

    def test_no_edit_requires_an_available_tool_outside_plan_mode(self):
        for path in WIRES:
            read = request(path)['tools'][:1]
            cases = [dict(request(path), metadata=dict(mode='plan')), dict(request(path), planMode=True),
                     dict(request(path), permission_mode='plan'), dict(request(path), tools=read),
                     dict(request(path), tool_choice='none'), dict(request(path), tool_choice=dict(type='none')),
                     dict(request(path), tool_choice=read[0])]
            for name in ('ExitPlanMode', 'plan_exit', 'exit_plan_mode'):
                body = request(path)
                body['tools'].append(dict(function=dict(name=name)) if path == CHAT else dict(name=name))
                cases.append(body)
            for i, body in enumerate(cases):
                with self.subTest(path=path, case=i):
                    self.unchanged(path, body, ended(path, visible(path, 'Done')))

    def test_no_edit_question_length_and_short_reply(self):
        for path in WIRES:
            for answer in ('Which file?  ', '哪个文件？', 'أي ملف؟', 'x' * 400, 'This is the answer. ' * 35):
                with self.subTest(path=path, answer=answer[:10]):
                    self.unchanged(path, request(path, 'How does it work?'), ended(path, visible(path, answer)))
            for reply in ('stop', 'wait for my go-ahead', 'x' * 39, 'x' * 40):
                body = request(path, extra=[assistant(path, 'OK'), dict(role='user', content=reply)])
                self.fake.calls.clear()
                self.fake.answer = lambda *_: (200, plain_text(path, 'OK'))
                self.send(path, body)
                self.assertEqual(len(self.fake.calls), 1 if len(reply) < 40 else 2)

    def test_codex_shell_and_context(self):
        done = codex_reply(dict(type='message', role='assistant', content=[dict(type='output_text', text='Done.')]))
        follow = codex()
        follow['input'].extend([assistant(RESPONSES, 'OK'), dict(role='user', content='stop')])
        for body in (codex('read-only'), codex(plan=True), follow, dict(codex(), tool_choice='none'),
                     dict(codex(), tool_choice=dict(type='function', name='view_image'))):
            self.unchanged(RESPONSES, body, done)
        body = codex()
        self.fake.calls.clear()
        self.fake.answer = lambda *_: (200, done)
        self.send(RESPONSES, body, {'session-id': 'one'})
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.last()['input'][:-2], body['input'])
        self.assertEqual(self.last()['input'][-1]['content'], local.NO_EDIT)
        self.assertEqual(self.relay.counts['finishes'], 1)
        self.assertEqual(self.relay.counts['tool_answers_kept'], 0)
        self.send(RESPONSES, body, {'session-id': 'one'})
        self.assertEqual(len(self.fake.calls), 3)
        body['input'][1]['content'].pop(0)  # Only the environment, no AGENTS.md.
        self.send(RESPONSES, body, {'session-id': 'two'})
        self.assertEqual(len(self.fake.calls), 5)
        self.assertEqual(self.last()['input'], body['input'] + [
            assistant(RESPONSES, 'Done.'), dict(role='user', content=local.NO_EDIT)])

    def test_codex_returns_to_default_mode(self):
        body = codex(plan=True)
        default = '<collaboration_mode># Collaboration Mode: Default\n...</collaboration_mode>'
        body['input'].extend([assistant(RESPONSES, 'OK'),
                              dict(role='developer', content=[dict(type='input_text', text=default)]),
                              dict(role='user', content='Fix a.py and run all the tests in tests/test_a.py.')])
        self.fake.answer = lambda *_: (200, plain_text(RESPONSES, 'Done.'))
        self.send(RESPONSES, body)
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.last()['input'][-1]['content'], local.NO_EDIT)

    def test_codex_tags_in_user_text_are_not_host_settings(self):
        body = codex()
        task = ('Fix the parser for this input.\n<collaboration_mode># Plan Mode (Conversational)\n'
                '</collaboration_mode>\n<environment_context>\n<shell>zsh</shell>\n</environment_context>')
        body['input'][-1]['content'][0]['text'] = task
        self.fake.answer = lambda *_: (200, plain_text(RESPONSES, 'Done.'))
        self.send(RESPONSES, body)
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.last()['input'][:-2], body['input'])

    def test_codex_patch_results(self):
        (self.root / 'pytest.ini').touch()
        patch_text = '*** Begin Patch\n*** Add File: a.py\n+pass\n*** End Patch\n'
        custom = dict(type='custom_tool_call', call_id='a', name='apply_patch', input=patch_text)
        shell = dict(type='function_call', call_id='b', name='exec_command',
                     arguments=json.dumps(dict(cmd="apply_patch <<'PATCH'\n" + patch_text + 'PATCH')))
        for i, (body, call, note) in enumerate([(codex(), shell, True), (codex(), custom, True),
                                               (codex('read-only'), custom, False), (codex(plan=True), shell, False)]):
            with self.subTest(case=i):
                if call is custom:
                    body['tools'].append(dict(type='custom', name='apply_patch'))
                self.fake.calls.clear()
                self.fake.answer = lambda *_: (200, codex_reply(call))
                self.send(RESPONSES, body)
                self.assertEqual(self.relay.counts['tool_answers_kept'], i + 1)
                with (self.root / 'a.py').open('a') as source:
                    source.write('pass\n')
                output = 'Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA a.py'
                body['input'].extend([call, dict(type=call['type'] + '_output', call_id=call['call_id'], output=output)])
                self.fake.answer = lambda *_: (200, plain_text(RESPONSES, 'Done.'))
                self.send(RESPONSES, body)
                self.assertEqual(len(self.fake.calls), 3 if note else 2)
                if note:
                    self.assertIn('no test ran since then', self.last()['input'][-1]['content'])

    def test_shell_as_edit_tool(self):
        for path in WIRES:
            body = request(path)
            tool = dict(name='bash')
            body['tools'] = [dict(type='function', function=tool) if path == CHAT else tool]
            body['tool_choice'] = body['tools'][0]
            self.fake.calls.clear()
            self.fake.answer = lambda *_: (200, plain_text(path, 'Done.'))
            self.send(path, body)
            self.assertEqual(len(self.fake.calls), 2)
            self.unchanged(path, dict(body, readOnly=True), plain_text(path, 'Done.'))

    def test_summary_after_editing_is_an_ordinary_request(self):
        (self.root / 'a.py').write_text('pass')
        for path in WIRES:
            for field in ('task', 'instructions', 'title'):
                with self.subTest(path=path, field=field):
                    self.fake.calls.clear()
                    summary = 'After editing, provide a short summary of the changes.'
                    body = request(path, 'Fix a.py. ' + summary) if field == 'task' else dict(
                        request(path), instructions=summary)
                    if field == 'title':
                        body['instructions'] = 'Generate a short session title.'
                    done = stream(path, [visible(path, 'Done'), STOP[path]])
                    self.fake.answer = lambda *_: (200, done)
                    self.send(path, body)
                    self.assertEqual(len(self.fake.calls), 2)
                    first = self.last(0)
                    self.assertIn('Project files', local.text(local.messages(first)[0]['content']))
                    self.assertEqual(first.get('extra_params', first)['thinking_budget_tokens'], 1024)

    def test_user_blocks_stay_intact_with_facts_and_retries(self):
        (self.root / 'a.py').write_text('pass')
        for path in WIRES:
            kind = 'input_text' if path == RESPONSES else 'text'
            task = [dict(type=kind, text='  a.py\n'), dict(type=kind, text='请稍等  ')]
            for answer in (ended(path), ended(path, visible(path, 'OK'))):
                self.fake.calls.clear()
                self.fake.answer = lambda *_: (200, answer)
                self.send(path, request(path, task))
                self.assertEqual(len(self.fake.calls), 2)
                for i in range(2):
                    blocks = local.messages(self.last(i))[0]['content']
                    self.assertEqual(blocks[:-1], task)
                    self.assertIn('Project files', blocks[-1]['text'])

    def test_plain_loop_empty_repetition_and_thought(self):
        self.relay.parts = {'loop'}
        for path in WIRES:
            for answer in ('', '<think>再看看</think>', '先看文件的内容再决定如何修改。' * 8):
                with self.subTest(path=path, answer=answer[:10]):
                    self.fake.calls.clear()
                    first = plain_text(path, answer)
                    second = plain_text(path, 'OK')
                    data = iter([first, second])
                    self.fake.answer = lambda *_: (200, next(data))
                    body = request(path, 'Why?')
                    del body['tools']
                    self.assertEqual(self.send(path, body), (200, second))
                    self.assertEqual(self.last().get('extra_params', self.last())['thinking_budget_tokens'], 0)
                    self.assertEqual(local.messages(self.last()), local.messages(body))

    def test_long_reasoning_keeps_tools_with_any_limit(self):
        for path in WIRES:
            for limits in [(384, 64), (1024, 256), (2048, 1024), None]:
                self.relay.think = limits
                self.fake.calls.clear()
                data = stream(path, [thought_frame(path, 'x' * 449), *TOOLS[path]])
                self.fake.answer = lambda *_: (200, data)
                for later in (False, True):
                    body = request(path, extra=[result(path)] if later else [])
                    self.assertEqual(self.send(path, body), (200, data))
                    params = self.last().get('extra_params', self.last())
                    self.assertEqual(params.get('thinking_budget_tokens'), limits and limits[later])
                self.assertEqual(len(self.fake.calls), 2)

    def test_limit_syntax(self):
        self.assertIsNone(local.limits('none'))
        self.assertEqual(local.limits('2048,1024'), (2048, 1024))
        for value in ('0', '1,', '1,-2', '1,2,3', 'x,y'):
            with self.assertRaises(local.argparse.ArgumentTypeError):
                local.limits(value)

    def test_plain_refusals_and_mixed_stop_messages(self):
        refusal = {
            CHAT: dict(choices=[dict(message=dict(refusal='No'), finish_reason='stop')]),
            MESSAGES: dict(content=[], stop_reason='refusal'),
            RESPONSES: dict(status='completed', output=[dict(type='message', content=[dict(type='refusal')])]),
        }
        for path in WIRES:
            data = json.dumps(refusal[path]).encode()
            self.fake.answer = lambda *_: (200, data)
            self.assertEqual(self.send(path, request(path)), (200, data))
            data = stream(path, [visible(path, 'Understood.'), STOP[path]])
            stop = dict(type='input_text' if path == RESPONSES else 'text', text='Stop')
            extra = [result(path)]
            if path == MESSAGES:
                extra[0]['content'].append(stop)
            else:
                extra.append(dict(role='user', content=[stop]))
            self.assertEqual(self.send(path, request(path, extra=extra)), (200, data))
        self.assertEqual(len(self.fake.calls), 6)
        self.assertEqual(self.relay.counts['tool_answers_kept'], 0)

    def test_all_user_turns_keep_browser(self):
        for path in WIRES:
            body = request(path, 'Always use the browser.', [dict(role='user', content='Fix a.py')])
            body['tools'].append(dict(type='function', function=dict(name='browser'))
                                 if path == CHAT else dict(name='browser'))
            self.fake.answer = lambda *_: (200, json.dumps(PLAIN[path]).encode())
            self.send(path, body)
            self.assertEqual(self.last()['tools'], body['tools'])

    def test_auxiliary_text_bypasses_relay_and_unsupported_limit_warns_once(self):
        self.fake.catalog = {'/api/version': b'{"version":"1"}'}
        self.relay.engine = local.engine(self.fake.server_address)
        with patch('sys.stderr', new_callable=io.StringIO) as errors:
            for path in WIRES:
                data = ended(path, visible(path, 'Title'))
                for prompt in ('Generate a short session title.', 'Summarize this conversation.',
                               'Compact this session.', ''):
                    body = request(path)
                    del body['tools']
                    if prompt:
                        body['instructions'] = prompt
                    self.unchanged(path, body, data)
                    self.assertEqual(self.last(), body)
            self.assertEqual(errors.getvalue(), '')
            self.fake.calls.clear()
            for path in WIRES:
                data = stream(path, [thought_frame(path, 'x' * 3889), *TOOLS[path]])
                self.fake.answer = lambda *_: (200, data)
                self.assertEqual(self.send(path, request(path)), (200, data))
            self.assertEqual(len(self.fake.calls), 3)
            self.assertEqual(len(errors.getvalue().splitlines()), 1)
            self.assertIn('limit', errors.getvalue())

    def test_identical_anonymous_requests_each_get_one_reminder(self):
        for path in WIRES:
            self.fake.calls.clear()
            data = ended(path, visible(path, 'Done'))
            self.fake.answer = lambda *_: (200, data)
            for _ in range(2):
                self.send(path, dict(request(path), user='same', prompt_cache_key='shared'))
            self.assertEqual(len(self.fake.calls), 4)

    def test_anonymous_tool_after_reminder_stays_in_turn(self):
        for path in WIRES:
            self.fake.calls.clear()
            done = ended(path, visible(path, 'Done'))
            tool = stream(path, TOOLS[path])
            data = iter([done, tool, done, done])
            self.fake.answer = lambda *_: (200, next(data))
            self.assertIn(b'read', self.send(path, request(path))[1])
            self.assertEqual(self.send(path, request(path, extra=[result(path)])), (200, done))
            self.assertEqual(len(self.fake.calls), 3)

    def test_tool_result_with_host_context_keeps_the_turn(self):
        context = '<system-reminder>Project information for this session.</system-reminder>'
        for path in WIRES:
            with self.subTest(path=path):
                self.fake.calls.clear()
                done = plain_text(path, 'Done')
                replies = iter([done, json.dumps(PLAIN[path]).encode(), done, done])
                self.fake.answer = lambda *_: (200, next(replies))
                self.send(path, request(path))
                extra = history(path, 'a', 'read', {}, 'ok')
                if path == MESSAGES:
                    extra[-1]['content'].append(dict(type='text', text=context))
                else:
                    extra[-1]['output' if path == RESPONSES else 'content'] += context
                self.assertEqual(self.send(path, request(path, extra=extra)), (200, done))
                self.assertEqual(len(self.fake.calls), 3)
                self.assertEqual(local.messages(self.last())[-1], extra[-1])
                self.assertEqual(self.last().get('extra_params', self.last())['thinking_budget_tokens'], 256)

    def test_anonymous_turn_matches_any_call_and_any_result(self):
        for path in WIRES:
            for streaming in (False, True):
                for key in ('a', 'b'):
                    with self.subTest(path=path, streaming=streaming, key=key):
                        self.fake.calls.clear()
                        self.relay.turns.clear()
                        events = json.loads(json.dumps(TOOLS[path]))
                        plain = json.loads(json.dumps(PLAIN[path]))
                        if path == CHAT:
                            calls = plain['choices'][0]['message']['tool_calls']
                            calls.append(dict(calls[0], id='b'))
                            events.insert(2, dict(choices=[dict(delta=dict(tool_calls=[dict(calls[1], index=1)]))]))
                        elif path == MESSAGES:
                            block = dict(plain['content'][0], id='b')
                            plain['content'].append(block)
                            events.insert(3, dict(events[1], index=1, content_block=block))
                        else:
                            item = dict(plain['output'][0], call_id='b')
                            plain['output'].append(item)
                            events.insert(3, dict(events[1], output_index=1, item=item))
                        done = ended(path, visible(path, 'Done')) if streaming else json.dumps(PLAIN_END[path]).encode()
                        tool = stream(path, events) if streaming else json.dumps(plain).encode()
                        data = iter([done, tool, done, done])
                        self.fake.answer = lambda *_: (200, next(data))
                        self.assertIn(b'read', self.send(path, request(path))[1])
                        extra = [result(path, key), result(path, 'unknown')]
                        if path == MESSAGES:
                            extra[1]['content'] += extra[0]['content']
                            extra = extra[1:]
                        self.assertEqual(self.send(path, request(path, extra=extra)), (200, done))
                        self.assertEqual(len(self.fake.calls), 3)

    def test_failed_retry_restores_first_reply(self):
        for path in WIRES:
            for events in ([STOP[path]], [THOUGHT[path], STOP[path]], [visible(path, 'Done'), STOP[path]]):
                first = stream(path, events + ([dict(type='message_stop')] if path == MESSAGES else []))
                for failure in [(503, b'{"error":"offline"}'), (200, stream(path, [dict(type='error')])),
                                (200, stream(path, [TOOLS[path][0]])), (200, b'{"error":"busy"}'), None]:
                    with self.subTest(path=path, events=events, failure=failure):
                        self.fake.calls.clear()
                        data = iter([(200, first), failure])
                        self.fake.answer = lambda *_: next(data)
                        self.assertEqual(self.send(path, request(path)), (200, first))
                        self.assertEqual(len(self.fake.calls), 2)
            self.fake.calls.clear()
            plain = json.dumps(PLAIN_END[path]).encode()
            data = iter([(200, plain), (503, b'{"error":"offline"}')])
            self.fake.answer = lambda *_: next(data)
            self.assertEqual(self.send(path, request(path)), (200, plain))
            self.assertEqual(len(self.fake.calls), 2)

    def test_retry_disconnect_after_text_or_tool(self):
        for path in WIRES:
            for start in (visible(path, 'Done'), THOUGHT[path]):
                first = stream(path, [start, STOP[path]] + ([dict(type='message_stop')] if path == MESSAGES else []))
                for fragment in (visible(path, 'partial'), TOOLS[path][1]):
                    for truncate in (True, False):
                        with self.subTest(path=path, start=start, fragment=fragment, truncate=truncate):
                            self.fake.calls.clear()
                            partial = stream(path, [TOOLS[path][0], fragment]).removesuffix(b'data: [DONE]\n\n')
                            def broken(handler, body):
                                if len(self.fake.calls) == 1:
                                    return 200, first
                                handler.send_response(200)
                                handler.send_header('Content-Type', 'text/event-stream')
                                if truncate:
                                    handler.send_header('Content-Length', str(len(partial) + 10))
                                handler.end_headers()
                                handler.wfile.write(partial)
                            self.fake.answer = broken
                            self.assertEqual(self.send(path, request(path)), (200, first))
                            self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.relay.counts['tool_answers_kept'], 0)

    def test_retry_needs_text_or_tools(self):
        for path in WIRES:
            for value in ('Done', 'I will try again. ' * 6):
                for empty in ('', '  ', '<think>still thinking</think>'):
                    with self.subTest(path=path, value=value, empty=empty):
                        self.fake.calls.clear()
                        first = plain_text(path, value)
                        answers = iter([first, plain_text(path, empty)])
                        self.fake.answer = lambda *_: (200, next(answers))
                        self.assertEqual(self.send(path, request(path)), (200, first))
                        self.assertEqual(len(self.fake.calls), 2)

    def test_retry_needs_a_complete_last_event(self):
        for path in WIRES:
            for start in (visible(path, 'Done'), THOUGHT[path]):
                first = ended(path, start)
                for retry in (ended(path), ended(path, THOUGHT[path]), stream(path, TOOLS[path]).rstrip(),
                              ended(path, visible(path, 'partial')).removesuffix(b'\n' if path == CHAT else b'\r\n')):
                    with self.subTest(path=path, start=start, retry=retry[-50:]):
                        self.fake.calls.clear()
                        answers = iter([first, retry])
                        self.fake.answer = lambda *_: (200, next(answers))
                        self.assertEqual(self.send(path, request(path)), (200, first))
                        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.relay.counts['tool_answers_kept'], 0)

    def test_retry_needs_both_a_stop_reason_and_a_stream_ending(self):
        for path in WIRES:
            first = ended(path, visible(path, 'Done'))
            partial = stream(path, TOOLS[path][:2])
            if path == MESSAGES:
                partial += stream(path, [dict(type='message_stop')])
            for broken in (partial, stream(path, [visible(path, 'partial'), STOP[path]]).removesuffix(
                    b'data: [DONE]\n\n') if path != RESPONSES else stream(path, [visible(path, 'partial')])):
                with self.subTest(path=path, broken=broken):
                    self.fake.calls.clear()
                    answers = iter([first, broken])
                    self.fake.answer = lambda *_: (200, next(answers))
                    self.assertEqual(self.send(path, request(path)), (200, first))
                    self.assertEqual(len(self.fake.calls), 2)

    def test_failed_retry_during_live_repetition_closes_each_stream(self):
        for path in WIRES:
            with self.subTest(path=path):
                self.fake.calls.clear()
                phrase = 'I should check the file before I change it. ' * 8
                first = [TOOLS[path][0], thought_frame(path, phrase)]
                if path == MESSAGES:
                    first.insert(1, dict(type='content_block_start', index=0,
                                         content_block=dict(type='thinking', thinking='')))
                data = stream(path, first).removesuffix(b'data: [DONE]\n\n')
                def live(handler, body):
                    if len(self.fake.calls) > 1:
                        return 503, b'{"error":"offline"}'
                    handler.send_response(200)
                    handler.send_header('Content-Type', 'text/event-stream')
                    handler.end_headers()
                    handler.wfile.write(data)
                    handler.connection.settimeout(3)
                    handler.connection.recv(1)
                self.fake.answer = live
                status, reply = self.send(path, request(path))
                self.assertEqual(status, 200)
                self.assertEqual(len(self.fake.calls), 2)
                self.assertTrue(reply.startswith(data))
                self.assertNotIn(b'offline', reply)
                end = frames(reply[len(data):])
                if path == CHAT:
                    self.assertEqual(end[0]['choices'][0]['finish_reason'], 'stop')
                    self.assertTrue(reply.endswith(b'data: [DONE]\n\n'))
                elif path == MESSAGES:
                    self.assertEqual([e['type'] for e in end], ['content_block_stop', 'message_delta', 'message_stop'])
                    self.assertEqual(end[0]['index'], 0)
                    self.assertEqual(end[1]['delta']['stop_reason'], 'end_turn')
                else:
                    self.assertEqual(end[-1]['type'], 'response.completed')

    def test_terminal_frame_with_text_is_never_lost(self):
        final = dict(choices=[dict(delta=dict(content=' later.'), finish_reason='stop')])
        data = stream(CHAT, [visible(CHAT, 'Try'), final])
        self.fake.answer = lambda *_: (200, data)
        self.assertEqual(self.send(CHAT, request()), (200, data))
        self.assertEqual(len(self.fake.calls), 1)

    def test_headers_and_text_before_eof_and_no_visible_loop_replacement(self):
        self.relay.parts = {'loop'}
        for path in WIRES:
            headers, received = threading.Event(), threading.Event()
            first = stream(path, [visible(path, 'A visible sentence with more than eight different words. ' * 6)])
            first = first.removesuffix(b'data: [DONE]\n\n')
            rest = stream(path, [STOP[path]])
            def wait(handler, body):
                handler.send_response(200)
                handler.send_header('Content-Type', 'text/event-stream')
                handler.end_headers()
                if headers.wait(1):
                    handler.wfile.write(first)
                if received.wait(1):
                    handler.wfile.write(rest)
            self.fake.answer = wait
            conn = HTTPConnection(*self.relay.server_address, timeout=3)
            self.addCleanup(conn.close)
            conn.request('POST', path, json.dumps(dict(request(path, 'What is this?'), stream=True)))
            with conn.getresponse() as reply:
                headers.set()
                self.assertEqual(reply.read(len(first)), first)
                received.set()
                self.assertEqual(reply.read(), rest)
        self.assertEqual(len(self.fake.calls), 3)

    def test_visible_finish_continues_one_stream(self):
        for path in WIRES:
            self.fake.calls.clear()
            item = dict(type='message', id='m', content=[dict(type='output_text', text='Done')])
            first = [TOOLS[path][0], visible(path, 'Done')]
            if path == MESSAGES:
                first.insert(1, dict(type='content_block_start', index=0, content_block=dict(type='text', text='')))
                first.append(dict(type='content_block_stop', index=0))
            if path == RESPONSES:
                first.append(dict(type='response.output_item.done', output_index=0, item=item))
            first.append(STOP[path])
            if path == MESSAGES:
                first.append(dict(type='message_stop'))
            second = json.loads(json.dumps(TOOLS[path]))
            if path == CHAT:
                second.insert(1, visible(path, 'Checking.'))
                first = [dict(e, id='original') for e in first]
                second = [dict(e, id='next') for e in second]
            if path == MESSAGES:
                second[1]['index'] = second[2]['index'] = 1
                second[1:1] = [first[1], visible(path, 'Checking.'), first[3]]
                second.insert(-2, dict(type='content_block_stop', index=1))
            if path == RESPONSES:
                first[0] = dict(type='response.created', response=dict(id='original', status='in_progress'))
                first[-1] = dict(type='response.completed', response=dict(id='original', output=[item]))
                more = dict(item, id='m2', content=[dict(type='output_text', text='Checking.')])
                second[1]['output_index'] = second[2]['output_index'] = 1
                second[-1]['response'].update(id='next', output=[more, second[1]['item']])
                second[1:1] = [visible(path, 'Checking.'), dict(type='response.output_item.done', output_index=0, item=more)]
                for batch in (first, second):
                    for i, event in enumerate(batch):
                        event['sequence_number'] = i
            data = iter([stream(path, first), stream(path, second)])
            self.fake.answer = lambda *_: (200, next(data))
            status, reply = self.send(path, dict(request(path), stream=True))
            self.assertEqual(status, 200)
            self.assertEqual(len(self.fake.calls), 2)
            self.assertIn('Done', reply.decode())
            self.assertIn('Checking.', reply.decode())
            self.assertIn('read', reply.decode())
            self.assertEqual(local.messages(self.last())[-2], assistant(path, 'Done'))
            events = frames(reply)
            kinds = [e.get('type') for e in events]
            if path == CHAT:
                self.assertEqual(reply.count(b'[DONE]'), 1)
                self.assertEqual({e['id'] for e in events}, {'original'})
                self.assertEqual(reply.count(b'"assistant"'), 1)
                self.assertEqual([c['finish_reason'] for e in events for c in e['choices']
                                  if c.get('finish_reason')], ['tool_calls'])
            if path == MESSAGES:
                self.assertEqual(kinds.count('message_start'), 1)
                self.assertEqual(kinds.count('message_stop'), 1)
                self.assertEqual([e['index'] for e in events if 'index' in e], [0, 0, 0, 1, 1, 1, 2, 2, 2])
            if path == RESPONSES:
                self.assertEqual(kinds.count('response.created'), 1)
                self.assertEqual(kinds.count('response.completed'), 1)
                self.assertEqual(events[-1]['response']['id'], 'original')
                self.assertEqual(events[-1]['response']['output'], [item, more, second[3]['item']])
                self.assertEqual(events[-2]['output_index'], 2)
                self.assertEqual([e['sequence_number'] for e in events], list(range(len(events))))

    def test_wire_bytes_and_no_key(self):
        for path in WIRES:
            for streaming in (False, True):
                with self.subTest(path=path, stream=streaming):
                    data = stream(path, TOOLS[path]) if streaming else json.dumps(PLAIN[path], indent=1).encode()
                    self.fake.answer = lambda *_: (200, data)
                    headers = {'Authorization': 'Bearer secret', 'X-Api-Key': 'secret', 'Cookie': 'secret'}
                    self.assertEqual(self.send(path + '?key=secret', dict(request(path), stream=streaming), headers),
                                     (200, data))
                    route, sent, raw = self.fake.calls[-1]
                    self.assertEqual(route, path)
                    self.assertNotIn('secret', str(sent))
                    params = self.last() if path == CHAT else self.last()['extra_params']
                    self.assertTrue(params['chat_template_kwargs']['enable_thinking'])
                    self.assertEqual(params['thinking_budget_tokens'], 1024)
                    self.assertIn('reasoning_budget_message', params)
        self.assertEqual(len(self.fake.calls), 6)

    def test_finish_and_thought_retry_all_wires(self):
        for path in WIRES:
            for loop in (False, True):
                with self.subTest(path=path, loop=loop):
                    self.fake.calls.clear()
                    first = ended(path, THOUGHT[path] if loop else visible(path, 'Done'))
                    second = stream(path, TOOLS[path])
                    answers = iter([first, second])
                    self.fake.answer = lambda *_: (200, next(answers))
                    self.assertIn(b'read', self.send(path, dict(request(path), stream=True))[1])
                    self.assertEqual(len(self.fake.calls), 2)
                    if loop:
                        params = self.last() if path == CHAT else self.last()['extra_params']
                        self.assertFalse(params['chat_template_kwargs']['enable_thinking'])
                    else:
                        self.assertEqual(local.messages(self.last())[-1]['content'], local.NO_EDIT)

    def test_repair_keeps_invalid_tool_references(self):
        blocks = [dict(type='tool_reference')]
        blocks.extend(dict(type='tool_reference', tool_name=name) for name in (None, '', 7, ['Read']))
        items = [dict(type='tool_result', content=blocks + [None, 'keep']),
                 dict(type='tool_result', content=None), None]
        before = json.dumps(items)
        self.assertFalse(local.repair(items, MESSAGES, False))
        self.assertEqual(json.dumps(items), before)

    def test_tool_search_results_in_history_and_reminder(self):
        extra = []
        for key in ('a', 'b'):
            blocks = [dict(type='tool_reference', tool_name=name) for name in ('Read', 'Edit')]
            blocks.insert(1, dict(type='text', text='keep'))
            extra += history(MESSAGES, key, 'ToolSearch', dict(query='files'), blocks)
        body = request(MESSAGES, extra=extra + [dict(role='user', content='Fix the bug in a.py and run all the tests.')])
        self.fake.answer = lambda *_: (200, plain_text(MESSAGES, 'Done'))
        self.send(MESSAGES, body)
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.last()['messages'][-1]['content'], local.NO_EDIT)
        self.relay.parts = set()
        del body['tools']
        self.send(MESSAGES, body)
        self.assertEqual(len(self.fake.calls), 3)
        for i in range(3):
            for index in (2, 4):
                result = self.last(i)['messages'][index]['content'][0]
                self.assertEqual(result['content'], [dict(type='text', text=t) for t in
                                                     ('You can now call Read.', 'keep', 'You can now call Edit.')])

    def test_images_in_messages_and_tool_results(self):
        for vision in (False, True, None, 'false', 0):
            props = {} if vision is None else dict(modalities=dict(vision=vision))
            self.fake.catalog['/props'] = json.dumps(props).encode()
            self.relay = self.start(local.Relay(self.fake.server_address, project=self.root, without=local.PARTS))
            for path, image in [(CHAT, dict(type='image_url', image_url=dict(url='data:image/png;base64,AA=='))),
                                (MESSAGES, dict(type='image', source=dict(type='base64', data='AA=='))),
                                (RESPONSES, dict(type='input_image', file_id='file-a'))]:
                with self.subTest(path=path, vision=vision):
                    kind = 'input_text' if path == RESPONSES else 'text'
                    keep = dict(type=kind, text='keep')
                    blocks = [image, keep, image]
                    extra = history(path, 'a', 'read', dict(content=[image]), blocks)
                    body = request(path, blocks, extra)
                    del body['tools']
                    self.unchanged(path, body, plain_text(path, 'OK'))
                    if vision is False:
                        note = dict(type=kind, text='This model cannot see images.')
                        fixed = [note, keep, note]
                        expected = history(path, 'a', 'read', dict(content=[image]), fixed)
                        self.assertEqual(local.messages(self.last()), [dict(role='user', content=fixed), *expected])
                    else:
                        self.assertEqual(self.fake.calls[-1][2], json.dumps(body, indent=2).encode())

    def test_streamed_reminders_keep_repaired_tool_results(self):
        self.fake.catalog['/props'] = b'{"model_path":"small","modalities":{"vision":false}}'
        self.relay = self.start(local.Relay(self.fake.server_address, project=self.root))
        for path, kind in zip(WIRES, ('image_url', 'image', 'input_image')):
            with self.subTest(path=path):
                blocks = [dict(type=kind)]
                if path == MESSAGES:
                    blocks.append(dict(type='tool_reference', tool_name='Read'))
                extra = history(path, 'a', 'ToolSearch' if path == MESSAGES else 'read', {}, blocks)
                body = dict(request(path, extra=extra), stream=True)
                answers = iter([ended(path, visible(path, 'Done')), stream(path, TOOLS[path])])
                self.fake.answer = lambda *_: (200, next(answers))
                self.fake.calls.clear()
                reply = self.send(path, body, {'session-id': 'images'})
                self.assertIn(b'read', reply[1])
                self.assertEqual(len(self.fake.calls), 2)
                first = local.messages(self.last(0))
                self.assertIn('cannot see images', str(first))
                if path == MESSAGES:
                    self.assertIn('call Read', str(first))
                self.assertEqual(local.messages(self.last()), first + [
                    assistant(path, 'Done'), dict(role='user', content=local.NO_EDIT)])

    def test_valid_blocks_keep_original_bytes_without_parts(self):
        self.fake.catalog['/props'] = b'{"modalities":{"vision":false}}'
        self.relay = self.start(local.Relay(self.fake.server_address, project=self.root, without=local.PARTS))
        for path in WIRES:
            kind = 'input_text' if path == RESPONSES else 'text'
            blocks = [dict(type=kind, text='  image_url, tool_reference, 请  ')]
            extra = history(path, 'a', 'read', dict(type='image'), blocks)
            body = request(path, blocks, extra)
            self.unchanged(path, body, plain_text(path, 'OK'))
            self.assertEqual(self.fake.calls[-1][2], json.dumps(body, indent=2).encode())

    def test_disable_and_unknown_engine(self):
        self.relay.parts = set()
        body = request()
        self.assertEqual(self.send(CHAT, body), (200, self.done))
        self.assertEqual(self.fake.calls[-1][2], json.dumps(body, indent=2).encode())
        self.relay.parts = {'think'}
        self.relay.engine = ''
        self.send(CHAT, body)
        self.assertEqual(self.last(), body)

    def test_clean_answers_pass_through_on_every_wire(self):
        for path in WIRES:
            for data in (plain_text(path, 'Ready?'), ended(path, THOUGHT[path], visible(path, 'Ready?'))):
                self.unchanged(path, request(path), data)

    def test_model_override_and_no_credentials_in_body(self):
        self.relay.model = 'chosen'
        body = dict(request(), api_key='secret', authorization='secret')
        self.send(CHAT, body)
        self.assertEqual(self.last()['model'], 'chosen')
        self.assertNotIn(b'secret', self.fake.calls[0][2])
        self.assertNotIn(b'secret', self.fake.calls[1][2])

    def test_parts_switch_off_individually(self):
        (self.root / 'a.py').write_text('pass')
        body = request()
        body['tools'].append({'type': 'function', 'function': {'name': 'WebFetch'}})
        for disabled in local.PARTS:
            with self.subTest(disabled=disabled):
                self.fake.calls.clear()
                self.relay.parts = local.PARTS - {disabled}
                thought = stream(CHAT, [THOUGHT[CHAT], STOP[CHAT]])
                data = thought if disabled == 'loop' else self.done
                self.fake.answer = lambda *_: (200, data)
                self.send(CHAT, body, {'X-Session-Id': disabled})
                first = self.last(0)
                self.assertEqual('thinking_budget_tokens' in first, disabled != 'think')
                self.assertEqual('Project files' in local.text(first['messages'][0]['content']), disabled != 'start')
                self.assertEqual(len(first['tools']), 3 if disabled == 'slim' else 2)
                self.assertEqual(len(self.fake.calls), 1 if disabled == 'finish' else 2)
                if disabled == 'loop':
                    self.assertIn('No project file', self.last()['messages'][-1]['content'])

    def test_models_errors_and_allowed_routes(self):
        self.assertEqual(self.send('/v1/models'), (200, MODELS))
        self.assertEqual(self.send('/props')[0], 404)
        self.assertEqual(self.send(CHAT, request(), {'Host': 'example.invalid'})[0], 403)
        self.assertEqual(self.send(CHAT, request(), {'Origin': 'http://example.invalid'})[0], 403)
        for url in ['https://localhost:9000', 'http://127.0.0.1:0', 'http://127.0.0.1:99999',
                    'http://localhost:1@host', 'http://0.0.0.0:9000', 'http://localhost:1/v1/other']:
            with self.assertRaises(ValueError):
                local.address(url)
        self.assertEqual(local.address('http://[::1]:8000/v1'), ('::1', 8000))
        data = b'{"error":{"message":"busy"}}'
        self.fake.answer = lambda *_: (503, data)
        self.assertEqual(self.send(CHAT, request()), (503, data))
        self.assertEqual(len(self.fake.calls), 1)

    def test_two_sessions_only_one_reminder_each(self):
        def answer(handler, body):
            if len(body['messages']) == 1:
                barrier.wait(timeout=2)
            return 200, self.done
        barrier = threading.Barrier(2)
        self.fake.answer = answer
        def ask(session):
            return self.send(CHAT, request(), {'x-session-id': session})
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(ask, ['one', 'two'])), [(200, self.done)] * 2)
        self.assertEqual(len(self.fake.calls), 4)
        self.fake.answer = lambda *_: (200, self.done)
        ask('one')
        ask('two')
        self.assertEqual(len(self.fake.calls), 6)

    def test_disconnect_cancels_wait_for_upstream(self):
        received = threading.Event()
        stopped = threading.Event()
        def waiting(handler, body):
            received.set()
            handler.connection.settimeout(3)
            if not handler.connection.recv(1):
                stopped.set()
        self.fake.answer = waiting
        with socket.create_connection(self.relay.server_address, timeout=3) as sock:
            req = 'POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Length: 2\r\n\r\n{}'
            sock.sendall((req % self.relay.server_port).encode())
            self.assertTrue(received.wait(2))
        self.assertTrue(stopped.wait(2))
        self.assertEqual(self.send('/v1/models'), (200, MODELS))

    def test_deadline(self):
        self.relay.seconds = 60
        for path in WIRES:
            with patch.object(local.time, 'monotonic', side_effect=[10, 58]):
                self.unchanged(path, request(path), plain_text(path, 'Done'))

    def test_facts_stay_fixed_and_optional_tools_return_when_used(self):
        (self.root / 'a.py').write_text('value = 1')
        (self.root / 'test_a.py').write_text('import unittest\n')
        (self.root / '.env').write_text('hidden')
        (self.root / 'link.py').symlink_to(self.root / '.env')
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[CHAT]).encode())
        body = request(task='Fix a.py and link.py')
        web = {'type': 'function', 'function': {'name': 'web_search'}}
        body['tools'].append(web)
        self.send(CHAT, body)
        first = self.last()
        self.assertNotIn(web, first['tools'])
        self.assertEqual(first['messages'][0]['content'][0]['text'], body['messages'][0]['content'])
        content = local.text(first['messages'][0]['content'])
        self.assertIn('value = 1', content)
        self.assertIn('python3 -m unittest', content)
        self.assertNotIn('hidden', content)
        self.assertNotIn('.env', content)
        self.assertLessEqual(len(content), 1200 + len('Fix a.py and link.py'))
        (self.root / 'a.py').write_text('value = 200')
        body['messages'] += [PLAIN[CHAT]['choices'][0]['message'], dict(role='tool', tool_call_id='a', content='1')]
        self.send(CHAT, body)
        self.assertEqual(first['tools'], self.last()['tools'])
        self.assertEqual(first['messages'][0], self.last()['messages'][0])
        self.assertEqual(self.last()['thinking_budget_tokens'], 256)
        body['messages'].append(dict(role='assistant', tool_calls=[web]))
        self.send(CHAT, body)
        self.assertIn(web, self.last()['tools'])

    def test_failing_tests_get_up_to_three_notes_but_only_after_new_work(self):
        (self.root / 'pytest.ini').write_text('[pytest]')
        for path in WIRES:
            with self.subTest(path=path):
                self.relay.turns.clear()
                headers = {'x-session-id': 'again' + path}
                self.begin_change(path, headers)
                extra, notes = [], []
                for i in range(5):
                    if i != 2:  # In round 2 it only talks and must not get a note.
                        (self.root / 'a.py').write_text('x = 1\n' * (i + 2))
                        extra += history(path, f'edit{i}', 'edit', {}, 'updated')
                        extra += history(path, f'test{i}', 'bash', dict(command='pytest'), '1 failed')
                    self.fake.calls.clear()
                    self.send(path, request(path, extra=extra), headers)
                    notes.append(len(self.fake.calls) - 1)
                    if notes[-1]:
                        content = local.text(local.messages(self.last())[-1]['content'])
                        self.assertIn('last test failed', content)
                        self.assertIs('undo only your own changes' in content, i == 3)
                self.assertEqual(notes, [1, 1, 0, 1, 0])

    def test_notes_follow_real_changes_and_last_test_in_this_turn(self):
        (self.root / 'pytest.ini').write_text('[pytest]')
        for path in WIRES:
            args = dict(command='python3 -m pytest -q')
            ok = history(path, 'pass', 'bash', args, 'OK')
            fail = history(path, 'fail', 'bash', args, '1 failed, 2 passed')
            edit = history(path, 'edit', 'edit', {}, 'updated')
            for i, (before, after, reason) in enumerate([
                    ([], [], None), (ok, [], None), ([], ok, None),
                    ([], edit, 'no test ran'), (ok, edit, 'no test ran'),
                    ([], ok + edit, 'no test ran'), ([], edit + ok, None),
                    ([], fail, 'last test failed'), ([], fail + ok, None), ([], ok + fail, 'last test failed')]):
                with self.subTest(path=path, reason=reason, case=i):
                    headers = {'x-session-id': str(i)}
                    self.begin_change(path, headers, before)
                    body = request(path, extra=before + after)
                    body['tools'] = body['tools'][:1]
                    self.send(path, body, headers)
                    self.assertEqual(len(self.fake.calls), 3 if reason else 2)
                    if reason:
                        retry = self.last()
                        note = local.messages(retry)[-1]['content']
                        for phrase in (reason, 'python3 -m pytest -q', 'not from the user', 'If the user allowed'):
                            self.assertIn(phrase, note)
                        self.assertLessEqual(retry.get('extra_params', retry)['thinking_budget_tokens'], 256)
                        self.send(path, body, headers)
                        self.assertEqual(len(self.fake.calls), 4)

    def test_change_needs_a_result_in_this_turn_and_no_plan_mode(self):
        (self.root / 'go.mod').write_text('module example')
        for path in WIRES:
            edit = history(path, 'a', 'edit', {}, 'updated')
            shell = history(path, 'a', 'bash', dict(command='go fmt ./...'), 'ok')
            read = history(path, 'a', 'read', {}, 'ok')
            for i, (extra, options, expected) in enumerate([
                    (read, {}, False), (edit[:1], {}, False), (shell[:1], {}, False),
                    (edit, dict(metadata=dict(mode='plan')), False), (shell, dict(readOnly=True), False),
                    (edit, dict(tools=[dict(name='ExitPlanMode')]), False),
                    (shell, {}, True), (edit, {}, True)]):
                with self.subTest(path=path, case=i):
                    headers = {'x-session-id': str(i)}
                    self.begin_change(path, headers)
                    self.send(path, dict(request(path, extra=extra), **options), headers)
                    self.assertEqual(len(self.fake.calls), 3 if expected else 2)
                    if expected:
                        self.assertIn('go test ./...', local.messages(self.last())[-1]['content'])

    def test_running_test_waits_for_its_own_exit(self):
        for path in WIRES:
            for code, report in [(0, False), (1, False), (0, True), (1, True)]:
                with self.subTest(path=path, code=code, report=report):
                    headers = {'x-session-id': f'{code}-{report}'}
                    self.begin_change(path, headers)
                    running = 'Process running with session ID 23\nOutput:\n'
                    if not code:
                        running += '1 failed\nProcess exited with code 1'
                    extra = history(path, 'a', 'edit', {}, 'updated')
                    extra += history(path, 'test', 'exec_command', dict(cmd='pytest'), running)
                    self.send(path, request(path, extra=extra), headers)
                    self.assertEqual(len(self.fake.calls), 2)
                    turn = self.relay.turns[-1]
                    self.assertIsNone(turn.failed)
                    for key, session, output in [('other', 24, 'Process exited with code 1'),
                                                 ('poll', 23, running), ('more', 23, 'OK'),
                                                 ('exit', 23, f'Process exited with code {code}')]:
                        if report and key == 'other':
                            (self.root / 'results.xml').write_text(f'<tests failures="{code}"/>')
                        extra += history(path, key, 'write_stdin', dict(session_id=session, chars=''), output)
                        self.fake.calls.clear()
                        self.send(path, request(path, extra=extra), headers)
                        self.assertEqual(len(self.fake.calls), 2 if key == 'exit' and code else 1)
                        self.assertIs(turn.failed, bool(code) if key == 'exit' else None)
                        self.assertEqual(turn.running, None if key == 'exit' else '23')
                    if code:
                        self.assertIn('last test failed', local.messages(self.last())[-1]['content'])

    def test_prefixed_test_commands(self):
        (self.root / 'pytest.ini').write_text('[pytest]')
        commands = [
            'PYTHONPATH=src pytest -q tests/test_a.py',
            "cd 'my app' && env A='x y' B=2 uv run python3 -m pytest -k 'a or b'",
            'cd x && poetry run pytest tests/test_a.py',
            'npx vitest run a.test.js',
            'npx --yes jest a.test.js',
            'uv run --frozen pytest -q',
            'uv run --project api pytest',
            "uv run --project 'my app' --python 3.11 --frozen pytest -q",
            'npx --package vitest@latest vitest run',
            'pnpm exec jest --runInBand',
            'env PATH=bin .venv/bin/pytest -q',
        ]
        for path in WIRES:
            for i, cmd in enumerate(commands + ['env A=1 echo pytest', 'uv run pytest-helper',
                                                'uv run --project api echo pytest', 'npx --yes echo jest',
                                                'npx --package jest echo ok']):
                for code in (0, 1):
                    with self.subTest(path=path, cmd=cmd, code=code):
                        headers = {'x-session-id': f'{i}-{code}'}
                        self.begin_change(path, headers)
                        extra = history(path, 'test', 'bash', dict(command=cmd), f'Process exited with code {code}')
                        self.send(path, request(path, extra=extra), headers)
                        if cmd in commands and not code:
                            self.assertEqual(len(self.fake.calls), 2)
                            continue
                        self.assertEqual(len(self.fake.calls), 3)
                        note = local.messages(self.last())[-1]['content']
                        if cmd in commands:
                            self.assertIn('last test failed', note)
                            self.assertIn(f'`{cmd}`', note)
                        else:
                            self.assertIn('no test ran', note)

    def test_last_test_keeps_its_arguments_over_the_discovered_command(self):
        (self.root / 'test_a.py').write_text('import unittest\n')
        cmd = "python3.11 -m unittest -v 'test_a.Case.test_one'"
        for path in WIRES:
            for after in (True, False):
                with self.subTest(path=path, after=after):
                    headers = {'x-session-id': str(after)}
                    extra = history(path, 'first', 'bash', dict(command='pytest -q'), 'OK')
                    test = history(path, 'last', 'exec_command', dict(cmd=cmd), 'Process exited with code 1')
                    if not after:
                        extra += test
                    self.begin_change(path, headers, extra)
                    extra += history(path, 'a', 'edit', {}, 'updated')
                    if after:
                        extra += test
                    self.send(path, request(path, extra=extra), headers)
                    self.assertEqual(len(self.fake.calls), 3)
                    note = local.messages(self.last())[-1]['content']
                    self.assertIn(f'Test command: `{cmd}`', note)
                    self.assertIn('last test failed' if after else 'no test ran', note)

    def test_new_turn_keeps_the_test_command_but_not_its_result(self):
        (self.root / 'pytest.ini').write_text('[pytest]')
        for path in WIRES:
            with self.subTest(path=path):
                args = dict(command=['python3', '-m', 'unittest', 'test_a.Case.test_one'])
                extra = history(path, 'old', 'shell', args, 'FAILED')
                extra += [assistant(path, 'Failed.'), dict(role='user', content='Fix it.')]
                self.begin_change(path, before=extra)
                extra += history(path, 'a', 'edit', {}, 'updated')
                self.send(path, request(path, extra=extra))
                self.assertEqual(len(self.fake.calls), 3)
                note = local.messages(self.last())[-1]['content']
                self.assertIn('no test ran', note)
                self.assertIn('`python3 -m unittest test_a.Case.test_one`', note)

    def test_note_does_not_repeat_an_edit_in_the_same_shell_call(self):
        test = "python3 -m pytest -k 'test_a or test_b' -q"
        for path in WIRES:
            with self.subTest(path=path):
                self.begin_change(path)
                args = dict(cmd='echo pass >> a.py && ' + test)
                extra = history(path, 'a', 'exec_command', args, 'Process exited with code 1')
                self.send(path, request(path, extra=extra))
                self.assertEqual(len(self.fake.calls), 3)
                note = local.messages(self.last())[-1]['content']
                self.assertIn(f'`{test}`', note)
                self.assertNotIn('echo', note)

    def test_changed_files_need_a_known_command(self):
        for path in WIRES:
            self.begin_change(path)
            self.send(path, request(path, extra=history(path, 'a', 'edit', {}, 'updated')))
            self.assertEqual(len(self.fake.calls), 2)

    def test_external_change_during_answer_with_start_off(self):
        self.relay.parts.remove('start')
        (self.root / 'go.mod').write_text('module example')
        for path in WIRES:
            self.fake.calls.clear()
            def edit(handler, body):
                (self.root / 'main.go').write_text('package main\n')
                return 200, plain_text(path, 'Done')
            self.fake.answer = edit
            self.send(path, request(path))
            self.assertEqual(len(self.fake.calls), 1)

    def test_repeat_only_once_even_when_second_answer_repeats(self):
        repeated = 'I should check the file before I change it. ' * 6
        data = json.dumps({'choices': [{'message': {'content': repeated}, 'finish_reason': 'stop'}]}).encode()
        self.fake.answer = lambda *_: (200, data)
        self.assertEqual(self.send(CHAT, request()), (200, data))
        self.assertEqual(len(self.fake.calls), 2)
        self.assertFalse(self.last()['chat_template_kwargs']['enable_thinking'])

    def test_retry_before_end_of_stream(self):
        released = threading.Event()
        done = stream(CHAT, [visible(CHAT, 'Done'), STOP[CHAT]])
        def answer(handler, body):
            if len(self.fake.calls) == 1:
                handler.send_response(200)
                handler.send_header('Content-Type', 'text/event-stream')
                handler.end_headers()
                phrase = 'I should check the file before I change it. ' * 8
                event = {'choices': [{'delta': {'reasoning_content': phrase}}]}
                handler.wfile.write(b'data: ' + json.dumps(event).encode() + b'\n\n')
                handler.connection.settimeout(3)
                if not handler.connection.recv(1):
                    released.set()
            else:
                return 200, done
        self.fake.answer = answer
        self.assertEqual(self.send(CHAT, request()), (200, done))
        self.assertTrue(released.wait(1))
        self.assertEqual(len(self.fake.calls), 2)

    def test_ollama_and_smaller_host_budget(self):
        self.fake.catalog = {'/api/version': b'{"version":"1"}'}
        self.assertEqual(local.engine(self.fake.server_address), 'ollama')
        for path, field, off in [(CHAT, 'reasoning_effort', 'none'), (MESSAGES, 'thinking', {'type': 'disabled'}),
                                 (RESPONSES, 'think', False)]:
            body = {}
            local.thinking(body, path, 'ollama', 64)
            self.assertEqual(body, {field: off})
        body = {'extra_params': {'id_slot': 3, 'reasoning_budget_tokens': 32},
                'chat_template_kwargs': {'other': 7}}
        local.thinking(body, RESPONSES, 'llama', 384)
        self.assertEqual(body['extra_params']['id_slot'], 3)
        self.assertEqual(body['extra_params']['chat_template_kwargs']['other'], 7)
        self.assertEqual(body['extra_params']['thinking_budget_tokens'], 32)
        body = {'reasoning': {'effort': 'none'}}
        local.thinking(body, RESPONSES, 'llama', 384)
        self.assertFalse(body['extra_params']['chat_template_kwargs']['enable_thinking'])

    def test_discovery_and_run_adapter(self):
        url = 'http://127.0.0.1:%s/v1' % self.fake.server_port
        self.assertEqual(local_hosts.discover(url), (url[:-3], 'small'))
        with patch.object(local_hosts, 'launch', return_value=(['host', 'arg'], {'TEST': 'local'})) as launch, \
                patch.object(local.subprocess, 'Popen') as start, patch.object(local.signal, 'signal'):
            start.return_value.wait.return_value = 7
            code = local.main(['run', 'pi', '--upstream', url, '--without', 'think,loop', '--', '--help'])
            self.assertEqual(code, 7)
            host, address, model, args = launch.call_args.args
            self.assertEqual((host, model, args), ('pi', 'small', ['--help']))
            self.assertEqual(local.address(address)[0], '127.0.0.1')
            start.assert_called_once_with(['host', 'arg'], env={'TEST': 'local'})

    def test_discovery_choices_and_hangup_during_run(self):
        url = 'http://127.0.0.1:%s' % self.fake.server_port
        self.fake.catalog['/v1/models'] = b'{"data":[{"id":"small"},{"id":"large"}]}'
        for path, host in zip(WIRES, ['pi', 'claude', 'codex']):
            args = ['run', host, '--upstream', url, '--think', '384,64', '--project', str(self.root)]
            signals = {}
            with patch.object(local_hosts, 'launch', return_value=([host], {})) as launch, \
                    patch.object(local.subprocess, 'Popen') as spawn, patch('sys.stdin', io.StringIO('2\n')) as stdin, \
                    patch('sys.stderr', new_callable=io.StringIO) as errors, \
                    patch.object(local.signal, 'signal', side_effect=signals.__setitem__):
                for flags in ([], ['--model', 'missing']):
                    with self.assertRaises(SystemExit) as error:
                        local.main(args + flags)
                    self.assertEqual(error.exception.code, 2)
                    self.assertIn('large', errors.getvalue())
                    self.assertIn('small', errors.getvalue())
                    errors.seek(0)
                    errors.truncate()
                launch.assert_not_called()
                stdin.isatty = lambda: True
                child = spawn.return_value
                child.poll.return_value = None
                def wait(timeout=None):
                    if timeout:
                        return 0
                    _, relay, model, _ = launch.call_args.args
                    self.assertEqual(model, 'small')
                    conn = HTTPConnection(*local.address(relay), timeout=3)
                    self.fake.answer = lambda *_: (200, json.dumps(PLAIN[path]).encode())
                    conn.request('POST', path, json.dumps(request(path)))
                    with conn.getresponse() as reply:
                        self.assertEqual(json.loads(reply.read()), PLAIN[path])
                    conn.close()
                    self.assertEqual(self.last().get('extra_params', self.last())['thinking_budget_tokens'], 384)
                    signals[local.signal.SIGHUP](local.signal.SIGHUP, None)
                child.wait.side_effect = wait
                with self.assertRaises(SystemExit):
                    local.main(args)
                child.terminate.assert_called_once()
                child.wait.assert_called_with(timeout=3)
                with self.assertRaises(OSError):
                    socket.create_connection(local.address(launch.call_args.args[1]), timeout=.5)

    def test_serve_stops_when_parent_changes(self):
        output = io.StringIO()
        with patch.object(local.os, 'getppid', side_effect=[11, 12]), \
                patch.object(local.signal, 'signal') as install, patch('sys.stdout', output):
            local.main(['serve', '--upstream', 'http://localhost:%d' % self.fake.server_port])
        record, counts = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(counts, dict(requests=0, tool_answers_kept=0, loops_stopped=0, finishes=0,
                                      tools_removed=0, characters_added=0))
        self.assertEqual(record['pid'], local.os.getpid())
        self.assertEqual({call.args[0] for call in install.call_args_list}, {local.signal.SIGHUP, local.signal.SIGTERM})
        with self.assertRaises(OSError):
            socket.create_connection(local.address(record['url']), timeout=.5)

    def test_serve_counts_on_signal(self):
        signals = {}
        output = io.StringIO()
        def replies():
            for path in WIRES:
                body = request(path)
                body['tools'].append(dict(name='browser'))
                tool = stream(path, TOOLS[path])
                data = iter([stream(path, [THOUGHT[path], STOP[path]]), tool,
                             ended(path, visible(path, 'Done')), tool])
                self.fake.answer = lambda *_: (200, next(data))
                for _ in range(2):
                    self.assertIn(b'read', self.send(path, body)[1])
            signals[local.signal.SIGTERM](local.signal.SIGTERM, None)
        with patch.object(local, 'Relay', return_value=self.relay), \
                patch.object(self.relay, 'handle_request', side_effect=replies), \
                patch.object(local.signal, 'signal', side_effect=signals.__setitem__), \
                patch('sys.stdout', output), self.assertRaises(SystemExit):
            local.main(['serve', '--upstream', 'http://localhost:9000', '--think', 'none'])
        record, counts = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(record['url'], self.relay.url)
        self.assertEqual(counts, dict(requests=6, tool_answers_kept=6, loops_stopped=3, finishes=3,
                                      tools_removed=6, characters_added=3 * len(local.NO_EDIT)))

    def test_tool_stream_reaches_client_before_eof(self):
        received = threading.Event()
        first = stream(MESSAGES, TOOLS[MESSAGES][:2])
        rest = stream(MESSAGES, TOOLS[MESSAGES][2:])
        def wait_for_client(handler, body):
            handler.send_response(200)
            handler.send_header('Content-Type', 'text/event-stream')
            handler.end_headers()
            handler.wfile.write(first)
            if received.wait(2):
                handler.wfile.write(rest)
        self.fake.answer = wait_for_client
        conn = HTTPConnection(*self.relay.server_address, timeout=3)
        self.addCleanup(conn.close)
        conn.request('POST', MESSAGES, json.dumps(dict(request(MESSAGES), stream=True)))
        with conn.getresponse() as reply:
            self.assertEqual(reply.read(len(first)), first)
            received.set()
            self.assertEqual(reply.read(), rest)

    def test_preserve_project_instructions_and_stabilize_billing_stamp(self):
        system = 'x-anthropic-billing-header: cc_version=1.2; cc_entrypoint=cli; cch=12345;Keep my rule.'
        body = dict(request(MESSAGES), system=[dict(type='text', text=system)])
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[MESSAGES]).encode())
        self.send(MESSAGES, body)
        self.assertEqual(self.last()['system'][0]['text'], 'Keep my rule.')
        self.relay.parts = {'start'}
        self.send(MESSAGES, body)
        self.assertEqual(self.last()['system'], body['system'])

    def test_unsupported_budget_and_model_specific_effort(self):
        self.relay.engine = {}
        thought = {'choices': [{'delta': {'reasoning_content': 'x' * 2400}}]}
        unfinished = stream(CHAT, [thought])
        done = stream(CHAT, [visible(CHAT, 'Done'), STOP[CHAT]])
        replies = iter([unfinished, stream(CHAT, [thought, STOP[CHAT]]), done])
        self.fake.answer = lambda *_: (200, next(replies))
        self.assertEqual(self.send(CHAT, request()), (200, unfinished))
        self.assertEqual(self.send(CHAT, request()), (200, done))
        self.assertNotIn('chat_template_kwargs', self.last())
        self.assertEqual(local.messages(self.last()), local.messages(self.last(-2)))
        catalog = {'small': {'allowed_options': ['low', 'off'], 'default': 'high'}}
        body = {'model': 'small'}
        local.thinking(body, RESPONSES, catalog, 384)
        self.assertEqual(body['reasoning']['effort'], 'low')
        local.thinking(body, RESPONSES, catalog, 0)
        self.assertEqual(body['reasoning']['effort'], 'off')

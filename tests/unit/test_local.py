"""Replay local server wire formats. No model or host is started."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from skills.forkwing.scripts import local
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
THOUGHT = {
    CHAT: {'choices': [{'delta': {'reasoning_content': 'still thinking'}}]},
    MESSAGES: {'type': 'content_block_delta', 'delta': {'type': 'thinking_delta', 'thinking': 'wait'}},
    RESPONSES: {'type': 'response.reasoning_text.delta', 'delta': 'wait'},
}


def stream(path, events):
    wire = b': ping\r\n\r\n'
    for event in events:
        if path != CHAT:
            wire += b'event: ' + event['type'].encode() + b'\r\n'
        wire += b'data: ' + json.dumps(event).encode() + b'\r\n\r\n'
    return wire + (b'data: [DONE]\n\n' if path == CHAT else b'')


def request(path=CHAT, task='Fix a.py', extra=()):
    tool = dict(name='read', description='Read a file')
    body = dict(model='small', tools=[{'type': 'function', 'function': tool}] if path == CHAT else [tool])
    body['input' if path == RESPONSES else 'messages'] = [dict(role='user', content=task), *extra]
    return body


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.respond(200, self.server.catalog.get(self.path, b'{}'))

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        self.server.calls.append((self.path, self.headers, raw))
        answer = self.server.answer(self, json.loads(raw))
        if answer:
            self.respond(*answer)

    def respond(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8' if data.startswith(b':') else 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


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
                    self.assertEqual(params['thinking_budget_tokens'], 384)
                    self.assertIn('reasoning_budget_message', params)
        self.assertEqual(len(self.fake.calls), 6)

    def test_finish_and_thought_retry_all_wires(self):
        for path in WIRES:
            for loop in (False, True):
                with self.subTest(path=path, loop=loop):
                    self.fake.calls.clear()
                    first = stream(path, ([THOUGHT[path]] if loop else []) + [STOP[path]])
                    second = stream(path, TOOLS[path])
                    answers = iter([first, second])
                    self.fake.answer = lambda *_: (200, next(answers))
                    self.assertEqual(self.send(path, dict(request(path), stream=True)), (200, second))
                    self.assertEqual(len(self.fake.calls), 2)
                    if loop:
                        params = self.last() if path == CHAT else self.last()['extra_params']
                        self.assertFalse(params['chat_template_kwargs']['enable_thinking'])
                    else:
                        self.assertEqual(local.messages(self.last())[-1]['content'], 'No project file has changed.')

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
        examples = {
            CHAT: (self.done, {'choices': [{'delta': {'content': 'Done'}}]}),
            MESSAGES: (b'{"content":[{"type":"text","text":"Done"}],"stop_reason":"end_turn"}',
                       {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'Done'}}),
            RESPONSES: (b'{"object":"response","status":"completed","output":[]}',
                        {'type': 'response.output_text.delta', 'delta': 'Done'}),
        }
        for path, (plain, delta) in examples.items():
            for data in (plain, stream(path, [THOUGHT[path], delta, STOP[path]])):
                self.fake.answer = lambda *_: (200, data)
                self.assertEqual(self.send(path, request(path, task='What is this?')), (200, data))
        self.assertEqual(len(self.fake.calls), 6)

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
                self.assertEqual('Project files' in first['messages'][0]['content'], disabled != 'start')
                self.assertEqual(len(first['tools']), 2 if disabled == 'slim' else 1)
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

    def test_questions_and_deadline(self):
        for task in ('How can I fix this?', 'Fix it?', 'Explain how to fix this.',
                     'Do not edit files. Review a.py.', 'Why did this break'):
            self.send(CHAT, request(task=task))
            self.assertEqual(self.last()['messages'][0]['content'], task)
        self.relay.seconds = 60
        with patch.object(local.time, 'monotonic', side_effect=[10, 58]):
            self.send(CHAT, request())
        self.assertEqual(len(self.fake.calls), 6)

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
        content = first['messages'][0]['content']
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
        self.assertEqual(self.last()['thinking_budget_tokens'], 64)
        body['messages'].append(dict(role='assistant', tool_calls=[web]))
        self.send(CHAT, body)
        self.assertIn(web, self.last()['tools'])

    def test_no_reminder_after_success_and_retry_after_failed_or_stale_test(self):
        for path in WIRES:
            def history(name, command, result):
                args = dict(command=command)
                if path == MESSAGES:
                    return [dict(role='assistant', content=[dict(type='tool_use', id=name, name=name, input=args)]),
                            dict(role='user', content=[dict(type='tool_result', tool_use_id=name, content=result)])]
                if path == RESPONSES:
                    return [dict(type='function_call', call_id=name, name=name, arguments=json.dumps(args)),
                            dict(type='function_call_output', call_id=name, output=result)]
                call = dict(type='function', id=name, function=dict(name=name, arguments=json.dumps(args)))
                return [dict(role='assistant', tool_calls=[call]), dict(role='tool', tool_call_id=name, content=result)]
            edit = history('edit', '', 'File updated')
            ok = history('bash', 'python3 -m unittest', 'OK')
            fail = history('bash', 'pytest -q', '1 failed, 2 passed')
            for i, (events, note) in enumerate([(edit + ok, None), (ok + edit, 'No test ran after'),
                                               (edit + fail, 'The last test run failed.')]):
                with self.subTest(path=path, note=note):
                    self.fake.calls.clear()
                    self.fake.answer = lambda *_: (200, stream(path, [STOP[path]]))
                    self.send(path, request(path, task='Fix issue %s' % i, extra=events))
                    self.assertEqual(self.last(0).get('extra_params', self.last(0))['thinking_budget_tokens'], 64)
                    self.assertEqual(len(self.fake.calls), 2 if note else 1)
                    if note:
                        self.assertIn(note, local.messages(self.last())[-1]['content'])

    def test_real_file_change_and_docs_only(self):
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[CHAT]).encode())
        self.send(CHAT, request())
        (self.root / 'a.py').write_text('pass')
        self.fake.answer = lambda *_: (200, self.done)
        self.send(CHAT, request())
        self.assertEqual(self.last()['messages'][-1]['content'], 'No test ran after the last change.')
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[CHAT]).encode())
        self.send(CHAT, request(task='Update README.md'))
        (self.root / 'README.md').write_text('New text')
        self.fake.answer = lambda *_: (200, self.done)
        self.send(CHAT, request(task='Update README.md'))
        self.assertEqual(len(self.fake.calls), 5)

    def test_repeat_only_once_even_when_second_answer_repeats(self):
        repeated = 'I should check the file before I change it. ' * 6
        data = json.dumps({'choices': [{'message': {'content': repeated}, 'finish_reason': 'stop'}]}).encode()
        self.fake.answer = lambda *_: (200, data)
        self.assertEqual(self.send(CHAT, request()), (200, data))
        self.assertEqual(len(self.fake.calls), 2)
        self.assertFalse(self.last()['chat_template_kwargs']['enable_thinking'])

    def test_retry_before_end_of_stream(self):
        released = threading.Event()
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
                return 200, self.done
        self.fake.answer = answer
        self.assertEqual(self.send(CHAT, request()), (200, self.done))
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
        self.assertEqual(local.discover(url, None), (self.fake.server_address, 'small'))
        adapter = Mock()
        adapter.launch.return_value = (['host', 'arg'], {'TEST': 'local'})
        with patch.dict('sys.modules', {'skills.forkwing.scripts.local_hosts': adapter}), \
                patch.object(local.subprocess, 'Popen') as start, patch.object(local.signal, 'signal'):
            start.return_value.wait.return_value = 7
            code = local.main(['run', 'pi', '--upstream', url, '--without', 'think,loop', '--', '--help'])
            self.assertEqual(code, 7)
            host, address, model, args = adapter.launch.call_args.args
            self.assertEqual((host, model, args), ('pi', 'small', ['--help']))
            self.assertEqual(local.address(address)[0], '127.0.0.1')
            start.assert_called_once_with(['host', 'arg'], env={'TEST': 'local'})

    def test_serve_stops_when_parent_changes(self):
        output = io.StringIO()
        with patch.object(local.os, 'getppid', side_effect=[11, 12]), \
                patch.object(local.signal, 'signal') as install, patch('sys.stdout', output):
            local.main(['serve', '--upstream', 'http://localhost:%d' % self.fake.server_port])
        record = json.loads(output.getvalue())
        self.assertEqual(len(output.getvalue().splitlines()), 1)
        self.assertEqual(record['pid'], local.os.getpid())
        self.assertEqual(install.call_args.args[0], local.signal.SIGTERM)
        with self.assertRaises(OSError):
            socket.create_connection(local.address(record['url']), timeout=.5)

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
        replies = iter([stream(CHAT, [thought]), self.done])
        self.fake.answer = lambda *_: (200, next(replies))
        self.assertEqual(self.send(CHAT, request()), (200, self.done))
        self.assertNotIn('chat_template_kwargs', self.last())
        self.assertIn('directly', self.last()['messages'][-1]['content'])
        catalog = {'small': {'allowed_options': ['low', 'off'], 'default': 'high'}}
        body = {'model': 'small'}
        local.thinking(body, RESPONSES, catalog, 384)
        self.assertEqual(body['reasoning']['effort'], 'low')
        local.thinking(body, RESPONSES, catalog, 0)
        self.assertEqual(body['reasoning']['effort'], 'off')

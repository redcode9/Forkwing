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


def request(path=CHAT, task='Fix a.py', extra=()):
    tools = [dict(name='read'), dict(name='edit')]
    if path == CHAT:
        tools = [dict(type='function', function=t) for t in tools]
    body = dict(model='small', tools=tools)
    body['input' if path == RESPONSES else 'messages'] = [dict(role='user', content=task), *extra]
    return body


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

    def unchanged(self, path, body, data):
        self.fake.calls.clear()
        self.fake.answer = lambda *_: (200, data)
        self.assertEqual(self.send(path, body), (200, data))
        self.assertEqual(len(self.fake.calls), 1)

    def test_loop_needs_a_current_change_request(self):
        self.relay.parts = {'loop'}
        for path in WIRES:
            for task in ('Stop', 'Wait.', 'How do I fix this?', 'Review this. Fix a.py is the example.',
                         'Fix a.py. Stop before making changes.', ''):
                with self.subTest(path=path, task=task):
                    body = request(path, extra=[result(path), dict(role='user', content=task)])
                    self.unchanged(path, body, stream(path, [THOUGHT[path], STOP[path]]))
            if path == MESSAGES:
                mixed = result(path)
                mixed['content'].append(dict(type='text', text='Stop'))
                self.unchanged(path, request(path, extra=[mixed]), stream(path, [THOUGHT[path], STOP[path]]))
            self.fake.calls.clear()
            second = stream(path, TOOLS[path])
            data = iter([stream(path, [THOUGHT[path], STOP[path]]), second])
            self.fake.answer = lambda *_: (200, next(data))
            self.assertEqual(self.send(path, request(path)), (200, second))
            self.assertEqual(len(self.fake.calls), 2)

    def test_restrictions_block_both_retries(self):
        for path in WIRES:
            read = request(path)['tools'][:1]
            cases = [request(path, 'Fix a.py. Wait for my go-ahead.'),
                     request(path, 'Fix a.py. Ask before editing.'),
                     request(path, extra=[dict(role='developer', content='Do not edit files.')]),
                     dict(request(path), system=[dict(type='text', text='This project is read-only.')]),
                     dict(request(path), instructions='Wait for my go-ahead.'),
                     dict(request(path), metadata=dict(mode='plan')),
                     dict(request(path), permission_mode='plan'),
                     dict(request(path), tools=read),
                     dict(request(path), tool_choice='none'),
                     dict(request(path), tool_choice=dict(type='none')),
                     dict(request(path), tool_choice=read[0])]
            for i, body in enumerate(cases):
                for event in (visible(path, 'Done'), THOUGHT[path]):
                    with self.subTest(path=path, case=i, event=event):
                        self.unchanged(path, body, stream(path, [event, STOP[path]]))

    def test_refusals_and_blockers_end_the_turn(self):
        repeated = 'I am not going to make that change. ' * 6
        plain = {CHAT: dict(choices=[dict(message=dict(content=repeated), finish_reason='stop')]),
                 MESSAGES: dict(content=[dict(type='text', text=repeated)], stop_reason='end_turn'),
                 RESPONSES: dict(status='completed', output=[dict(type='message', content=[
                     dict(type='output_text', text=repeated)])])}
        for path in WIRES:
            for answer in ('I am not going to make that change.', 'I’m not going to edit a.py.',
                           'I decided not to make that change.', 'Blocked by a missing dependency.',
                           'The file was not found.', 'Permission denied.', 'Done. Which one? ' + 'x' * 310,
                           'Done reading. I am not going to make that change.', 'I ran into an obstacle.'):
                with self.subTest(path=path, answer=answer):
                    self.unchanged(path, request(path), stream(path, [visible(path, answer), STOP[path]]))
            self.unchanged(path, request(path), json.dumps(plain[path]).encode())
        plain[RESPONSES]['output'].insert(0, PLAIN_END[RESPONSES]['output'][0])
        self.unchanged(RESPONSES, request(RESPONSES), json.dumps(plain[RESPONSES]).encode())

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
                    self.assertIn('Project files', local.messages(first)[0]['content'])
                    self.assertEqual(first.get('extra_params', first)['thinking_budget_tokens'], 1024)

    def test_finish_respects_questions_plans_refusals_and_later_users(self):
        for path in WIRES:
            for task, answer in [('Fix a.py', 'Which file should I edit? I need the path.'),
                                 ('Fix a.py', 'I cannot make that change.'),
                                 ('Fix a.py', 'I won’t do that.'),
                                 ('Fix a.py', 'Plan: edit the file, then test.'),
                                 ('Fix a.py', 'I will update the file.'),
                                 ('Fix a.py', 'Waiting for approval.'),
                                 ('Fix a.py', 'Stopped.'),
                                 ('Fix a.py. Plan only.', 'Done'),
                                 ('Fix a.py. Ask first.', 'Done'),
                                 ('Stop', 'Understood.')]:
                with self.subTest(path=path, task=task, answer=answer):
                    self.fake.calls.clear()
                    data = stream(path, [visible(path, answer), STOP[path]])
                    self.fake.answer = lambda *_: (200, data)
                    extra = [dict(role='user', content=task)] if task == 'Stop' else []
                    body = request(path, 'Fix a.py' if extra else task, extra)
                    self.assertEqual(self.send(path, body), (200, data))
                    self.assertEqual(len(self.fake.calls), 1)
            for mode in ('Plan mode is active', 'Approval mode', 'Wait for approval before editing.'):
                data = stream(path, [visible(path, 'Done'), STOP[path]])
                self.fake.calls.clear()
                self.send(path, dict(request(path), instructions=mode))
                self.assertEqual(len(self.fake.calls), 1)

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

    def test_titles_bypass_relay_and_unsupported_limit_warns_once(self):
        self.fake.catalog = {'/api/version': b'{"version":"1"}'}
        self.relay.engine = local.engine(self.fake.server_address)
        with patch('sys.stderr', new_callable=io.StringIO) as errors:
            for path in WIRES:
                data = stream(path, [THOUGHT[path], STOP[path]])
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
            data = stream(path, [STOP[path]])
            self.fake.answer = lambda *_: (200, data)
            for _ in range(2):
                self.send(path, dict(request(path), user='same', prompt_cache_key='shared'))
            self.assertEqual(len(self.fake.calls), 4)

    def test_anonymous_tool_after_reminder_stays_in_turn(self):
        for path in WIRES:
            self.fake.calls.clear()
            done = stream(path, [STOP[path]])
            tool = stream(path, TOOLS[path])
            data = iter([done, tool, done, done])
            self.fake.answer = lambda *_: (200, next(data))
            self.assertEqual(self.send(path, request(path)), (200, tool))
            self.assertEqual(self.send(path, request(path, extra=[result(path)])), (200, done))
            self.assertEqual(len(self.fake.calls), 3)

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
                        done = stream(path, [STOP[path]]) if streaming else json.dumps(PLAIN_END[path]).encode()
                        tool = stream(path, events) if streaming else json.dumps(plain).encode()
                        data = iter([done, tool, done, done])
                        self.fake.answer = lambda *_: (200, next(data))
                        self.assertEqual(self.send(path, request(path)), (200, tool))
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
            self.assertEqual(local.messages(self.last())[-2], dict(role='assistant', content='Done'))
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
        self.assertEqual(self.last()['thinking_budget_tokens'], 256)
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
                    self.assertEqual(self.last(0).get('extra_params', self.last(0))['thinking_budget_tokens'], 256)
                    self.assertEqual(len(self.fake.calls), 2 if note else 1)
                    if note:
                        self.assertIn(note, local.messages(self.last())[-1]['content'])

    def test_real_file_change_and_docs_only(self):
        headers = {'x-session-id': 'same-turn'}
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[CHAT]).encode())
        self.send(CHAT, request(), headers)
        (self.root / 'a.py').write_text('pass')
        self.fake.answer = lambda *_: (200, self.done)
        self.send(CHAT, request(), headers)
        self.assertEqual(self.last()['messages'][-1]['content'], 'No test ran after the last change.')
        self.fake.answer = lambda *_: (200, json.dumps(PLAIN[CHAT]).encode())
        self.send(CHAT, request(task='Update README.md'), headers)
        (self.root / 'README.md').write_text('New text')
        self.fake.answer = lambda *_: (200, self.done)
        self.send(CHAT, request(task='Update README.md'), headers)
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
                             stream(path, [STOP[path]]), tool])
                self.fake.answer = lambda *_: (200, next(data))
                for _ in range(2):
                    self.assertEqual(self.send(path, body), (200, tool))
            signals[local.signal.SIGTERM](local.signal.SIGTERM, None)
        with patch.object(local, 'Relay', return_value=self.relay), \
                patch.object(self.relay, 'handle_request', side_effect=replies), \
                patch.object(local.signal, 'signal', side_effect=signals.__setitem__), \
                patch('sys.stdout', output), self.assertRaises(SystemExit):
            local.main(['serve', '--upstream', 'http://localhost:9000', '--think', 'none'])
        record, counts = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(record['url'], self.relay.url)
        self.assertEqual(counts, dict(requests=6, tool_answers_kept=6, loops_stopped=3, finishes=3,
                                      tools_removed=6, characters_added=3 * len('No project file has changed.')))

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
        self.assertIn('directly', self.last()['messages'][-1]['content'])
        catalog = {'small': {'allowed_options': ['low', 'off'], 'default': 'high'}}
        body = {'model': 'small'}
        local.thinking(body, RESPONSES, catalog, 384)
        self.assertEqual(body['reasoning']['effort'], 'low')
        local.thinking(body, RESPONSES, catalog, 0)
        self.assertEqual(body['reasoning']['effort'], 'off')

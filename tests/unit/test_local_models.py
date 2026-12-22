from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, 'skills/forkwing/scripts')
from core.local import adapt_local, discover, entries, fetch
from core.models import resolve
from core.repository import context


class LocalModels(unittest.TestCase):
    def setUp(self):
        self.runtime = json.loads(Path('tests/fixtures/runtime.json').read_text())
        self.runtime['provider'] = 'ollama'
        self.runtime['model']['observed'] = 'code:8b'
        self.tags = dict(models=[dict(name='code:8b', details=dict(family='qwen3'), digest='a')])
        self.live = dict(models=[dict(name='code:8b', context_length=4096, digest='a')])

    def test_exact_local_identity_and_context(self):
        with patch('core.local.fetch', side_effect=[self.tags, self.live]) as get:
            r = adapt_local(resolve(self.runtime))
            self.assertEqual([x.args for x in get.call_args_list], [(11434, '/api/tags'), (11434, '/api/ps')])
        self.assertEqual(r['local_profile']['architecture'], 'qwen3')
        self.assertIsNone(r['model']['requested'])
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'a').write_text('line\n'*100)
            args = dict(root=root, path='a', local_profile=r['local_profile'])
            self.assertEqual(len(context(args)['lines']), 20)
            self.assertEqual(len(context(dict(args, lines=85))['lines']), 85)
        self.assertNotIn('local_profile', resolve(r))

    def test_wrong_identity_and_unloaded(self):
        for observed, live in [(None, self.live), ('code', self.live), ('code:8b', {'models': []})]:
            self.runtime['model']['observed'] = observed
            with patch('core.local.fetch', side_effect=[self.tags, live]):
                self.assertEqual(adapt_local(resolve(self.runtime))['local_profile']['status'], 'unmatched')
        self.runtime['model']['evidence'] = [dict(source='host.turn', id='different')]
        with patch('core.local.fetch') as get:
            self.assertNotIn('local_profile', adapt_local(resolve(self.runtime)))
            get.assert_not_called()

    def test_instances_and_missing_services(self):
        lm = dict(models=[dict(type='embedding'), dict(type='llm', key='abc', architecture='llama',
                  loaded_instances=[dict(id='abc:2', config=dict(context_length=32768))])])
        with patch('core.local.fetch', side_effect=[OSError(), lm, {'data': [{'id': 'abc:2'}]}]):
            result = discover({})['catalogs']
        self.assertEqual(result['ollama']['status'], 'unavailable')
        self.assertEqual(result['lmstudio']['models'][0]['context_length'], 32768)
        self.assertIsNone(result['llamacpp']['models'][0]['context_length'])
        for bad in (dict(url='http://example.org'), dict(provider='unknown')):
            with self.assertRaises(ValueError):
                discover(bad)
        with self.assertRaises(ValueError):
            entries('llamacpp', {'data': [{'id': 'x'}, {'id': 'x'}]})

    def test_loopback_redirect_and_size(self):
        calls = []
        class Server(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                calls.append(self.path)
                self.send_response(302 if self.path == '/redirect' else 200)
                self.send_header('Location', '/unexpected')
                self.end_headers()
                self.wfile.write(b'{"models":[]}')
        with HTTPServer(('127.0.0.1', 0), Server) as srv:
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                self.assertEqual(fetch(srv.server_port, '/api/tags'), {'models': []})
                with self.assertRaises(ValueError):
                    fetch(srv.server_port, '/redirect')
                with patch('core.local.LIMIT', 4), self.assertRaises(ValueError):
                    fetch(srv.server_port, '/big')
            finally:
                srv.shutdown()
                thread.join()
        self.assertEqual(calls, ['/api/tags', '/redirect', '/big'])

    def test_sizes_and_explicit_opt_in(self):
        for size, expected in [(None, 20), (8192, 20), (8193, 40), (32768, 40), (32769, 80)]:
            self.live['models'][0]['context_length'] = size
            with patch('core.local.fetch', side_effect=[self.tags, self.live]) as get:
                runtime = resolve(self.runtime)
                get.assert_not_called()
                self.assertEqual(adapt_local(runtime)['local_profile']['read_lines'], expected)

    def test_claude_identity_stays_scoped(self):
        for model in ('claude-opus-5-6', 'claude-sonnet-5-6'):
            self.runtime['model']['observed'] = model
            self.assertEqual(resolve(dict(self.runtime, provider='anthropic'))['model']['family'], 'claude')
            self.assertEqual(resolve(self.runtime)['model']['family'], 'generic')

    def test_installed_is_not_running(self):
        for failure in (TimeoutError(), ValueError('bad response')):
            with patch('core.local.fetch', side_effect=[self.tags, failure]):
                profile = adapt_local(resolve(self.runtime))['local_profile']
            self.assertEqual(profile, {'status': 'unavailable'})
        self.live['models'][0]['digest'] = 'different'
        with patch('core.local.fetch', side_effect=[self.tags, self.live]):
            self.assertEqual(adapt_local(resolve(self.runtime))['local_profile']['status'], 'unavailable')

    def test_no_case_folding_or_invalid_context(self):
        self.runtime['model']['observed'] = 'Code:8b'
        with patch('core.local.fetch', side_effect=[self.tags, self.live]):
            self.assertEqual(adapt_local(resolve(self.runtime))['local_profile']['status'], 'unmatched')
        for bad in (True, 0, '4096', -10):
            self.live['models'][0]['context_length'] = bad
            self.assertIsNone(entries('ollama', self.tags, self.live)[0]['context_length'])
        with self.assertRaises(ValueError):
            discover({'provider': None})

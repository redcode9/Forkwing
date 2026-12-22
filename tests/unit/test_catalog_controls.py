"""Catalog reads have no permission to load models or submit prompts."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, 'skills/forkwing/scripts')
from core import local


class CatalogControls(unittest.TestCase):
    def test_read_only_server_controls(self):
        requests = []
        replies = {}
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def respond(self):
                requests.append((self.command, self.path, self.headers.get('Authorization'),
                                 self.headers.get('Content-Length')))
                status, body = replies.get(self.path, (403, {}))
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            do_GET = do_POST = respond

        with HTTPServer(('127.0.0.1', 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(server.shutdown)
            paths = {key: (server.server_port, path) for key, (_, path) in local.SERVERS.items()}
            with patch.dict(local.SERVERS, paths):
                models = [dict(name=name, digest=d) for name, d in [('one', 'a'), ('alias', 'a'), ('two', 'b')]]
                replies['/api/tags'] = 200, dict(models=models)
                replies['/api/ps'] = 200, dict(models=[models[0], models[2]])
                replies['/api/v1/models'] = 401, {}
                replies['/v1/models'] = 200, dict(data=[dict(id='alias')])
                result = local.discover({})['catalogs']
                self.assertEqual([x['loaded'] for x in result['ollama']['models']], [True, False, True])
                self.assertEqual(result['lmstudio']['status'], 'unavailable')
                self.assertIsNone(result['llamacpp']['models'][0]['loaded'])
                replies['/api/ps'] = 200, dict(models=[dict(name='one', digest='changed')])
                result = local.discover({'provider': 'ollama'})['catalogs']
                self.assertEqual(result['ollama'], dict(status='unavailable', models=[]))
                self.assertEqual(requests, [('GET', path, None, None) for path in
                    ('/api/tags', '/api/ps', '/api/v1/models', '/v1/models', '/api/tags', '/api/ps')])

    def test_router_distinguishes_unloaded_from_unknown(self):
        rows = [dict(id=label, status=dict(value=label)) for label in ('unloaded', 'loaded', 'loading')]
        rows.append(dict(id='standalone'))
        catalog = local.entries('llamacpp', {'data': rows})
        self.assertEqual([x['loaded'] for x in catalog], [False, True, None, None])
        with self.assertRaises(ValueError):
            local.entries('llamacpp', {'data': [dict(id='x', status='loaded')]})

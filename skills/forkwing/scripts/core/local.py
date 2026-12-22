"""Read-only, explicit local catalog discovery. No model loads or inference."""
import http.client
import json
import re
import socket
import threading
from .contracts import require

SERVERS = {'ollama': (11434, '/api/tags'), 'lmstudio': (1234, '/api/v1/models'),
           'llamacpp': (8080, '/v1/models')}
LIMIT = 1048576


def fetch(port, path):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=1)
    timer = None
    try:
        conn.request('GET', path, headers={'Accept': 'application/json', 'Connection': 'close'})
        # Bound slow headers as well as a body delivered one byte at a time.
        sock = conn.sock
        def expire():
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        timer = threading.Timer(2, expire)
        timer.start()
        response = conn.getresponse()
        require(response.status == 200, 'catalog unavailable')
        data = response.read(LIMIT + 1)
        require(len(data) <= LIMIT, 'catalog too large')
        require(response.length in (None, 0), 'truncated catalog')
        return json.loads(data)
    finally:
        if timer is not None:
            timer.cancel()
        conn.close()


def entries(provider, data, running=None):
    rows = data['data' if provider == 'llamacpp' else 'models']
    require(isinstance(rows, list) and len(rows) <= 512, 'invalid catalog')
    models = {}

    def add(name, architecture=None, context=None, loaded=None):
        require(isinstance(name, str) and 0 < len(name) <= 256 and name.isprintable()
                and name == name.strip() and name not in models, 'invalid or duplicate model')
        family = architecture if isinstance(architecture, str) and re.fullmatch(
            r'[a-zA-Z0-9._-]{1,64}', architecture) else None
        models[name] = dict(id=name, architecture=family, loaded=loaded,
                            context_length=context if type(context) is int and context > 0 else None)

    if provider == 'ollama':
        live = {}
        if running is not None:
            require(isinstance(running['models'], list), 'invalid running models')
            for item in running['models']:
                require(item['name'] not in live, 'duplicate running model')
                live[item['name']] = item
        for row in rows:
            name = row['name']
            item = live.get(name)
            if item and row.get('digest') and row['digest'] != item.get('digest'):
                raise ValueError('catalog changed')
            add(name, row.get('details', {}).get('family'), (item or {}).get('context_length'),
                item is not None if running is not None else None)
    elif provider == 'lmstudio':
        for row in rows:
            if row['type'] != 'llm':
                continue
            instances = row['loaded_instances']
            require(isinstance(instances, list) and len(instances) <= 512, 'invalid instances')
            if not instances:
                add(row['key'], row.get('architecture'), loaded=False)
            for item in instances:
                add(item['id'], row.get('architecture'), item['config'].get('context_length'), True)
    else:
        for row in rows:
            status = row.get('status', {})
            require(isinstance(status, dict), 'invalid router status')
            value = status.get('value')
            require(value is None or isinstance(value, str), 'invalid load state')
            add(row['id'], loaded={'loaded': True, 'unloaded': False}.get(value))
    require(len(models) <= 512, 'catalog too large')
    return list(models.values())


def discover(request):
    provider = request.get('provider')
    require('provider' not in request or provider in SERVERS, 'unsupported local provider')
    require(set(request) <= {'provider'}, 'only fixed loopback catalogs are supported')
    catalogs = {}
    for key in ([provider] if provider else SERVERS):
        port, path = SERVERS[key]
        try:
            data = fetch(port, path)
            running = None
            if key == 'ollama':
                try:
                    running = fetch(port, '/api/ps')
                except (OSError, ValueError, http.client.HTTPException):
                    pass
            catalogs[key] = dict(status='ok', models=entries(key, data, running))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError,
                http.client.HTTPException):
            catalogs[key] = dict(status='unavailable', models=[])
    return dict(schema_version=1, catalogs=catalogs)


def adapt_local(runtime):
    provider = runtime.get('provider')
    if provider not in SERVERS or runtime.get('generic') or runtime['model']['conflict']:
        return runtime
    observed = runtime['model']['observed']
    if not observed:
        return dict(runtime, local_profile={'status': 'unmatched'})
    catalog = discover({'provider': provider})['catalogs'][provider]
    match = next((x for x in catalog['models'] if x['id'] == observed), None)
    status = 'unmatched' if catalog['status'] == 'ok' else 'unavailable'
    if match and provider == 'ollama' and match['loaded'] is None:
        return dict(runtime, local_profile={'status': 'unavailable'})
    if not match or match['loaded'] is False:
        return dict(runtime, local_profile={'status': status})
    context = match['context_length']
    # Advisory read size only. Never infer unused tokens or worker permissions.
    lines = 20 if context is None or context <= 8192 else 40 if context <= 32768 else 80
    return dict(runtime, local_profile=dict(match, status='matched', read_lines=lines))

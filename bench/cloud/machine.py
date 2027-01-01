"""Pinned Linux tools, weights and local HTTP endpoints."""
import base64, hashlib, http.client, json, os, re, socket, subprocess, tarfile, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Repository, relative file, SHA-256. Select a whole group, including both shards.
MODELS = {
    'ornith': ('ornith-ai/Ornith-1.5-9B-GGUF', [
        ('Ornith-1.5-9B-Q4_K_M.gguf', '70c112196e0b7023803c9762752e46d29e612a92c83f995bc3ba1ceb07e8fab6')]),
    'qwen': ('unsloth/Qwen4-35B-A3B-GGUF', [
        ('UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf', '8d1e8959bfc6d8311ddb67caf71b3334fccff0d74550abccf89b92babd1327cd'),
        ('UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00002-of-00002.gguf', '419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4')]),
    'small': ('unsloth/Qwen3-4B-Instruct-2507-GGUF', [
        ('Qwen3-4B-Instruct-2507-Q4_K_M.gguf', '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')]),
}
GH = 'https://github.com/'
NPM = 'https://registry.npmjs.org/'
LLAMA = GH + 'ggml-org/llama.cpp/releases/download/b13747/'
CUDA = 'llama-b13747-bin-ubuntu-cuda-12.8-x64.tar.gz'
TOOLS = {
    'node': (NPM + 'node-linux-x64/-/node-linux-x64-24.14.0.tgz',
             'BW+LjMox8A7Dh632x6aMw793/davUra1+JatUmW9abd62tlpzpTQGVL2ZqTRC2WNjnGyh91eWxZOpZOy4AK7KA=='),
    'claude': (NPM + '@anthropic-ai/claude-code-linux-x64/-/claude-code-linux-x64-2.1.355.tgz',
               'CSrXimA9mQr3AwlocgHq2Z0lIgEx23ISql434RXyrbVCVShcg5UWKJc0whjK9r5rrqsnTHjNV8lUPGOm6u+tjQ=='),
    'codex': (NPM + '@openai/codex/-/codex-0.180.0-linux-x64.tgz',
              'J4NDVus5omTCK+onN+a8KFUcXmP2ddc3FB/FPikrGQfIU5eJyMZ/5gu5bvp49+9pbbvx2YwO6VDMqmT+arcyQg=='),
    'opencode': (GH + 'anomalyco/opencode/releases/download/v2.7.0/opencode-linux-x64.tar.gz',
                 'da3079ad0a80fa2c4c751ac5a14e1d6f7877f2529cbc417a039fe563e7171c60'),
    'pi': (GH + 'earendil-works/pi/releases/download/v1.11.0/pi-linux-x64.tar.gz',
           '347e2f9f2a33eca08b60587e227ea9262772bf1f344708a9b7fc31f7d2bcb6ba'),
    'rg': (GH + 'BurntSushi/ripgrep/releases/download/15.1.0/ripgrep-15.1.0-x86_64-unknown-linux-musl.tar.gz',
           '1c9297be4a084eea7ecaedf93eb03d058d6faae29bbc57ecdaf5063921491599'),
    'legacy': (NPM + 'opencode-linux-x64/-/opencode-linux-x64-1.19.6.tgz',
               'SUQS023u46+2+wMUej1Cm8VSFpHUd2c6cO4m2r7suRaCgrdIjR1iXr7ebl31xb/gHzaYS65xnj1fxRqHpzhU1A=='),
    'cuda': (LLAMA + 'cudart-' + CUDA, 'c0f67d997ca7fbccdd3cfc3c632e9b80eab93e977298dbfb400b67c8403bf76d'),
    'llama-server': (LLAMA + CUDA, 'd34fed968cd261cc224afcc4e69a77c7e4201edc6442debca5a248e3767c0050'),
}

def fetch(path, url, expected):
    sha = hashlib.sha256() if len(expected) == 64 else hashlib.sha512()
    with urllib.request.urlopen(url, timeout=90) as src, path.open('xb') as out:
        for chunk in iter(lambda: src.read(2**20), b''):
            sha.update(chunk)
            out.write(chunk)
    if expected != (sha.hexdigest() if len(expected) == 64 else base64.b64encode(sha.digest()).decode()):
        raise ValueError('digest mismatch: ' + path.name)

def install(folder, weak, relay=False):
    folder.chmod(0o755)
    for name, (url, checksum) in TOOLS.items():
        if name == 'legacy' and not (weak or relay) or name in ('claude', 'codex', 'opencode', 'pi') and weak:
            continue
        print('install', name, flush=True)
        path = folder / 'download'
        fetch(path, url, checksum)
        dest = folder / ('libs' if name in ('cuda', 'llama-server') else name + '-files')
        with tarfile.open(path) as tar:
            tar.extractall(dest, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
        path.unlink()
        if name != 'cuda':
            exe = next(p for p in dest.rglob('opencode' if name == 'legacy' else name) if p.is_file())
            exe.chmod(0o755)
            (folder / name).symlink_to(exe)
    os.environ['PATH'] = str(folder) + ':' + os.environ['PATH']
    libs = {str(p.parent) for p in (folder / 'libs').rglob('*.so*')}
    os.environ['LD_LIBRARY_PATH'] = ':'.join(sorted(libs) + [os.getenv('LD_LIBRARY_PATH', '')])

def check_wire(port, slot=None):
    for i, wire in enumerate(sorted(set(WIRE.values()))):
        fixed = dict(id_slot=slot or 0)
        if slot is not None:
            fixed.update(seed=2212 + i)
        body = dict(model='local', **fixed)
        if wire == WIRE['codex']:
            body.update(input='Say OK', max_output_tokens=16)
        else:
            body.update(messages=[dict(role='user', content='Say OK')], max_tokens=16)
        if wire != WIRE['pi']:
            body.update(extra_params=fixed)
        reply = request(port, wire, body)
        if not any(reply.get(key) for key in ('content', 'output', 'choices')):
            raise RuntimeError('invalid reply from ' + wire)
        if slot is not None:
            slots = {s['id']: s for s in request(port, '/slots')}
            if slots[slot].get('params', {}).get('seed') != fixed['seed']:
                raise RuntimeError('server ignored seed or slot on ' + wire)
        print('checked', wire, port, flush=True)

def weights(model):
    repo, files = MODELS[model]
    for name, sha in files:
        fetch(Path(Path(name).name), f'https://huggingface.co/{repo}/resolve/main/{name}', sha)

def request(port, path, body=None, timeout=180):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)

def healthy(port, proc):
    for attempt, timeout in enumerate((2, 5, 30)):
        if attempt:
            time.sleep(1)
        if proc.poll() is not None:
            return False
        try:
            reply = request(port, '/health', timeout=timeout)
            if isinstance(reply, dict) and reply.get('status') == 'ok':
                return True
        except (OSError, ValueError, http.client.HTTPException):
            pass
    return False

def gpu_memory(cards):
    try:
        return sum(int(subprocess.check_output(
            ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits', '-i', card],
            text=True, timeout=10)) for card in cards.split(','))
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError(f'nvidia-smi could not measure GPU {cards}') from exc

@contextmanager
def servers(model, width, cards, *, binary='llama-server', weights=None, metal=False):
    files = [Path(Path(name).name) for name, _ in MODELS[model][1]]
    if weights is not None:
        files[0] = weights
    # Qwen4's second file holds one lookup table (per_layer_token_embd, 10,986 MiB). It stays off the cards.
    size = files[0].stat().st_size
    with ExitStack() as stack:
        engines = []
        for gpu in (['0,1'] if model == 'qwen' else map(str, range(cards))):
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            cmd = [binary, '-m', str(files[0]), '--alias', 'local',
                   '--port', str(port), '--host', '127.0.0.1', '--offline', '--no-webui', '--jinja',
                   '--slots', '--slot-save-path', stack.enter_context(tempfile.TemporaryDirectory()),
                   '--cache-ram', '0', '-c', str(32768 * width), '-np', str(width), '-ngl', '99',
                   '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
                   '--lazy-mode', 'off']  # By default Qwen4's table is read from disk on demand.
            log = stack.enter_context(tempfile.TemporaryFile())
            env = dict(os.environ, CUDA_VISIBLE_DEVICES=gpu)
            devices = subprocess.check_output([binary, '--list-devices'], env=env, timeout=30,
                                              stderr=subprocess.STDOUT)
            print(devices.decode(errors='replace'), flush=True)
            if metal and b'MTL0:' not in devices:
                raise RuntimeError('Metal unavailable')
            before = None if metal else gpu_memory(gpu)
            proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
            stack.callback(proc.wait)
            stack.callback(proc.kill)
            engines.append((port, proc, log, gpu, before))
        for port, proc, log, gpu, before in engines:
            then = time.monotonic()
            # Loading all 25 GB of Qwen4 took more than four minutes.
            while time.monotonic() - then < 900:
                if proc.poll() is not None:
                    log.seek(max(0, log.tell() - 1500))
                    raise RuntimeError(log.read().decode(errors='replace'))
                try:
                    if request(port, '/health', timeout=2)['status'] == 'ok':
                        break
                except OSError:
                    pass
                time.sleep(1)
            else:
                log.seek(max(0, log.seek(0, 2) - 3000))
                print(log.read().decode(errors='replace'), flush=True)
                raise TimeoutError('server startup')
            print(f'Server ready after {time.monotonic() - then:.0f} s', flush=True)
            if before is not None:
                used = gpu_memory(gpu) - before
                print(f'GPU {gpu} added {used} MiB for {size} model bytes', flush=True)
            if before is not None and used * 2**20 * 5 < size * 4:
                # Capacity retries catch RuntimeError. A CPU fallback must stop the run.
                log.seek(max(0, log.seek(0, 2) - 3000))
                print(log.read().decode(errors='replace'), flush=True)
                raise ValueError(f'GPU {gpu} added {used} MiB, below 80% of model size. Check CUDA.')
            slots = request(port, '/slots')
            if len(slots) != width or any(s['n_ctx'] < 32768 for s in slots):
                raise RuntimeError('short context')
        yield [(p, proc) for p, proc, *_ in engines]

def measure(engines, width, fixture, tokens=312):
    slots = [(p, i) for p, _ in engines for i in range(width)]
    ready = threading.Barrier(2 * len(slots))
    prompt = None
    if tokens > 312:
        source = Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts/check.py'
        prompt = request(engines[0][0], '/tokenize', dict(content=source.read_text()))['tokens'][:tokens]
        if len(prompt) != tokens or len(set(prompt)) < 100:
            raise RuntimeError('insufficient warm-up text')

    def probe(pair):
        port, i = pair
        body = dict(prompt=prompt or f'{width} {i}' + ' test' * tokens, id_slot=i, n_predict=128, temperature=0,
                    ignore_eos=True, cache_prompt=False)
        ready.wait(timeout=10)
        then = time.monotonic()
        result = request(port, '/completion', body, timeout=480 if tokens > 312 else 180)
        t = result['timings']
        if result['id_slot'] != i or t['predicted_n'] != 128 or t['prompt_n'] < tokens - 12:
            raise RuntimeError('incomplete calibration')
        return dict(elapsed=time.monotonic() - then, read=t['prompt_per_second'],
                    write=t['predicted_per_second'], port=port, slot=i, prompt_n=t['prompt_n'])

    with ThreadPoolExecutor(ready.parties) as pool:
        tests = [pool.submit(fixture, ready) for _ in slots]
        return [dict(row, fixture_s=test.result()) for row, test in zip(pool.map(probe, slots), tests)]


WIRE = dict(claude='/v1/messages', codex='/v1/responses', pi='/v1/chat/completions',
            opencode='/v1/chat/completions', driver='/v1/chat/completions')


def wire_for(host):
    return WIRE['opencode' if host == 'opencode1' else host]


def fixed_request(body, wire, slot, seed):
    fixed = dict(id_slot=slot)
    if seed is not None:
        fixed.update(seed=seed, timings_per_token=True)
    body.update(model='local', **fixed)
    if wire != WIRE['pi']:
        body['extra_params'] = {**(body.get('extra_params') or {}), **fixed}


def meter(line, count):
    """Keep only the latest cumulative counts."""
    try:
        event = json.loads(line.removeprefix(b'data:'))
    except ValueError:
        return
    if not isinstance(event, dict):
        return
    timing = event.get('timings')
    if isinstance(timing, dict):
        read, written = timing.get('prompt_n'), timing.get('predicted_n')
        if all(type(n) is int and n >= 0 for n in (read, written)):
            count.update(read=read, written=written)
            return
    # Non-streaming Responses replies omit timings in b13747.
    usage = event.get('usage')
    if not count and isinstance(usage, dict):
        details = usage.get('input_tokens_details')
        cached = details.get('cached_tokens') if isinstance(details, dict) else None
        total, written = usage.get('input_tokens'), usage.get('output_tokens')
        if all(type(n) is int and n >= 0 for n in (total, cached, written)) and cached <= total:
            count.update(read=total - cached, written=written)


def stop_stream(port, slot, result, link, count):
    """Read b13747's slot counters before cancellation resets them."""
    def snapshot():
        return next(s for s in request(port, '/slots', timeout=5) if s['id'] == slot)

    before = snapshot()
    if not before['is_processing']:
        return False  # Already finished. Read the buffered final timings.
    count.clear()
    result.close()
    link.close()
    end = time.monotonic() + 5
    while time.monotonic() < end:
        after = snapshot()
        if after['id_task'] != before['id_task']:
            break
        if not after['is_processing']:
            # With no draft model or context shift each further decode
            # appends one token to the slot, even while the socket closes.
            extra = after['n_prompt_tokens'] - before['n_prompt_tokens']
            written = before['next_token'][0]['n_decoded']
            if written and extra >= 0:
                count.update(read=before['n_prompt_tokens_processed'], written=written + extra)
            break
        time.sleep(.01)
    return True


def error_message(data):
    """Return a fixed diagnostic. The server may echo unquoted request text."""
    try:
        reply = json.loads(data)
    except (ValueError, RecursionError):
        return 'unrecognized'
    error = reply.get('error', reply) if isinstance(reply, dict) else None
    message = error.get('message') if isinstance(error, dict) else error
    if isinstance(message, str):
        message = message.rpartition('Jinja Exception: ')[2].strip()
        for prefix in ('Unexpected item type', 'image input is not supported', 'Cannot determine type',
                       'Loading model', 'Failed to parse', 'parse error', 'No user query'):
            if message.startswith(prefix):
                return prefix
        if re.match(r'request \([0-9]+ tokens\) exceeds', message):
            return 'request (N tokens) exceeds'
    return 'unrecognized'


@contextmanager
def proxy(port, slot, host, seed=None, usage=None, server_errors=None, listen=0):
    """One local URL per session. Never forward a key, header or arbitrary path."""
    wire = wire_for(host)
    calls = []
    lock = threading.Lock() if usage is not None else nullcontext()

    class Relay(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path not in ('/props', '/v1/models', '/health'):
                return self.send_error(403)
            Relay.forward(self, self.path, None)

        def do_POST(self):
            path = self.path.split('?')[0]
            if path == '/slots/0' and self.path.endswith('?action=erase'):
                self.rfile.read(int(self.headers.get('Content-Length', 0)))
                path = f'/slots/{slot}?action=erase'
                body = {}
            elif path in (wire, wire + '/count_tokens', wire + '/input_tokens'):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                fixed_request(body, wire, slot, seed)
            else:
                return self.send_error(403)
            # A retry must not reuse the slot until the old call is counted.
            with lock:
                Relay.forward(self, path, body)

        def forward(self, path, body):
            link = http.client.HTTPConnection('127.0.0.1', port, timeout=1800)
            count = None
            if usage is not None and path == wire:
                count = {}
                usage.append(count)
            try:
                if body is None:
                    link.request('GET', path)
                else:
                    link.request('POST', path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
                result = link.getresponse()
                if path == wire:
                    calls.append(result.status)
                self.send_response(result.status)
                self.send_header('Content-Type', result.getheader('Content-Type', 'application/json'))
                self.send_header('Connection', 'close')
                if result.status != 200:
                    error = dict(status=result.status, message='unrecognized')
                    if server_errors is not None:
                        server_errors.append(error)
                    if count is not None and 400 <= result.status < 500:
                        count.update(read=0, written=0)
                    data = result.read()
                    error['message'] = error_message(data)
                    self.end_headers()
                    self.wfile.write(data)
                    return
                drain = False
                try:
                    self.end_headers()
                except OSError:
                    if count is None or stop_stream(port, slot, result, link, count):
                        return
                    drain = True
                pending = b''
                while data := result.read1(65536):
                    if count is not None:
                        pending += data
                        if body.get('stream'):
                            *lines, pending = pending.split(b'\n')
                            for line in lines:
                                if line.startswith(b'data:'):
                                    meter(line, count)
                    if not drain:
                        try:
                            self.wfile.write(data)
                        except OSError:
                            if count is None or stop_stream(port, slot, result, link, count):
                                return
                            drain = True
                if count is not None and pending:
                    meter(pending, count)
            except OSError:
                self.close_connection = True
            finally:
                link.close()

    with ThreadingHTTPServer(('127.0.0.1', listen), Relay) as server:
        threading.Thread(target=server.serve_forever, args=(.05,), daemon=True).start()
        try:
            yield server.server_port, calls
        finally:
            server.shutdown()
            # A host can exit while the last disconnected call is settling.
            if usage is not None and lock.acquire(timeout=5):
                lock.release()

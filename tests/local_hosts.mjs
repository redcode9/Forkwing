import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const scripts = join(root, 'skills/forkwing/scripts');
const model = 'example/tiny:4b';

function project(t) {
  const dir = mkdtempSync(join(tmpdir(), 'fw-hosts-'));
  t.after(() => rmSync(dir, {recursive: true, force: true}));
  return dir;
}

async function run(command, args, cwd, env = process.env) {
  const child = spawn(command, args, {cwd, env, stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000});
  let output = '';
  for (const stream of [child.stdout, child.stderr]) stream.on('data', data => output += data);
  const [code] = await once(child, 'close');
  assert.equal(code, 0, output.slice(-1500));
  return output;
}

const python = (dir, code, args, env) => run('python3', ['-IB', '-c',
  'import sys; sys.path.insert(0,sys.argv.pop(1)); import local_hosts as h\n' + code,
  scripts, ...args], dir, env);

test('--local passes the host arguments and exit code through without installing', async t => {
  const dir = project(t);
  const bin = join(dir, 'bin/forkwing.mjs');
  mkdirSync(join(dir, 'bin'));
  mkdirSync(join(dir, 'skills/forkwing/scripts'), {recursive: true});
  copyFileSync(join(root, 'bin/forkwing.mjs'), bin);
  copyFileSync(join(root, 'package.json'), join(dir, 'package.json'));
  writeFileSync(join(dir, 'skills/forkwing/scripts/local.py'),
    'import sys, json\nprint(json.dumps(sys.argv[1:]))\nsys.exit(7)\n');
  const args = ['pi', '--model', model, '--think', '384,64', '--', '--print', 'two words', '--remove'];
  const child = spawn(process.execPath, [bin, '--local', ...args], {cwd: dir});
  let stdout = '';
  child.stdout.on('data', data => stdout += data);
  assert.deepEqual(await once(child, 'close'), [7, null]);
  assert.deepEqual(JSON.parse(stdout), ['run', ...args]);
  assert.deepEqual(readdirSync(dir).sort(), ['bin', 'package.json', 'skills']);
});

async function fixture(t, post, relay = false) {
  const server = createServer(async (req, res) => {
    if (relay) {
      assert.equal(req.headers.authorization, undefined);
      assert.equal(req.headers['x-api-key'], undefined);
      if (!['/v1/models', '/v1/chat/completions'].includes(req.url)) {
        return res.writeHead(404).end();
      }
    }
    if (req.method === 'GET') {
      assert.equal(req.url, '/v1/models');
      assert.equal(req.headers.authorization, undefined);
      res.setHeader('Content-Type', 'application/json');
      return res.end(JSON.stringify({data: [{id: model}]}));
    }
    let raw = '';
    for await (const part of req) raw += part;
    const body = JSON.parse(raw);
    const path = req.url.split('?')[0];
    post(path, body);
    res.writeHead(200, {'Content-Type': 'text/event-stream'});
    const send = (type, data) => res.write('event: ' + type + '\ndata: ' + JSON.stringify({type, ...data}) + '\n\n');
    const usage = {input_tokens: 10, output_tokens: 1};
    if (path === '/v1/messages') {
      send('message_start', {message: {id: 'msg_1', type: 'message', role: 'assistant', model, content: [], usage}});
      send('content_block_start', {index: 0, content_block: {type: 'text', text: ''}});
      send('content_block_delta', {index: 0, delta: {type: 'text_delta', text: 'pong'}});
      send('content_block_stop', {index: 0});
      send('message_delta', {delta: {stop_reason: 'end_turn'}, usage});
      send('message_stop', {});
    } else if (path === '/v1/responses') {
      const item = {id: 'msg_1', type: 'message', role: 'assistant', content: []};
      send('response.created', {response: {id: 'resp_1'}});
      send('response.output_item.added', {item, output_index: 0});
      send('response.output_text.delta', {delta: 'pong', output_index: 0, content_index: 0});
      item.content.push({type: 'output_text', text: 'pong'});
      send('response.output_item.done', {item, output_index: 0});
      send('response.completed', {response: {id: 'resp_1', output: [item], usage: {...usage, total_tokens: 11}}});
    } else {
      for (const [delta, finish_reason] of [[{role: 'assistant', content: 'pong'}, null], [{}, 'stop']]) {
        const chunk = {id: 'chatcmpl-1', object: 'chat.completion.chunk', model, created: 1,
          choices: [{index: 0, delta, finish_reason}]};
        res.write('data: ' + JSON.stringify(chunk) + '\n\n');
      }
      res.write('data: [DONE]\n\n');
    }
    res.end();
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => server.close());
  return 'http://127.0.0.1:' + server.address().port;
}

test('--local connects the relay to a fake Pi and server', {
  skip: !existsSync(join(scripts, 'local.py')) && 'Needs scripts/local.py',
}, async t => {
  const dir = project(t);
  const calls = [];
  const url = await fixture(t, (path, body) => calls.push([path, body.model]), true);
  writeFileSync(join(dir, 'pi'), `#!/usr/bin/env python3
import http.client, json, sys
from pathlib import Path
from urllib.parse import urlsplit
assert sys.argv[-2:] == ['--print', 'ping']
home = Path(sys.argv[sys.argv.index('--agent-dir') + 1])
provider = json.loads((home / 'models.json').read_text())['providers']['forkwing']
target = urlsplit(provider['baseUrl'])
assert target.hostname == '127.0.0.1' and target.port != ${new URL(url).port}
conn = http.client.HTTPConnection(target.hostname, target.port, timeout=5)
body = dict(model=provider['models'][0]['id'], messages=[dict(role='user', content='ping')], stream=True)
conn.request('POST', target.path+'/chat/completions', json.dumps(body),
             {'Content-Type':'application/json', 'Authorization':'Bearer fake', 'x-api-key':'fake'})
assert b'pong' in conn.getresponse().read()
`, {mode: 0o700});
  await run(process.execPath, [join(root, 'bin/forkwing.mjs'), '--local', 'pi',
    '--upstream', url, '--', '--print', 'ping'], dir, {HOME: dir, PATH: dir + ':' + process.env.PATH});
  assert.deepEqual(calls, [['/v1/chat/completions', model]]);
});

test('discovery only accepts a unique local model', async t => {
  const dir = project(t);
  const url = await fixture(t, assert.fail);
  await python(dir, `
import unittest
case = unittest.TestCase()
url, model = sys.argv[1:]
assert h.discover(url + '/v1/') == (url, model)
with case.assertRaisesRegex(ValueError, '--model'):
    h.discover(url, 'other')
for bad in ['https://localhost:80', 'http://example.org:8080', url+'@example.org', url+'?key=x']:
    with case.assertRaises(ValueError):
        h.discover(bad)
    with case.assertRaises(ValueError):
        h.launch('pi', bad, model, [])
seen = []
def catalog(base):
    seen.append(base)
    return {model, 'second'} if base.endswith(':1234') else {model}
h._catalog = catalog
with case.assertRaisesRegex(ValueError, '--upstream'):
    h.discover()
assert seen == ['http://127.0.0.1:' + str(p) for p in (8080,11434,1234)]
assert h.discover(model='second') == (seen[2], 'second')
h._catalog = lambda base: set()
with case.assertRaisesRegex(ValueError, 'Start a server'):
    h.discover()
`, [url, model]);
});

test('interactive launches use private settings and keep project files', async t => {
  const dir = project(t);
  const url = await fixture(t, assert.fail);
  await python(dir, `
import json, os, subprocess
from unittest.mock import patch
from pathlib import Path
url, model = sys.argv[1:]
os.environ.update(ANTHROPIC_API_KEY='old', OPENAI_API_KEY='old', OPENCODE_CONFIG='old')
for host in ('pi', 'claude', 'codex'):
    cmd, env = h.launch(host, url, model, [])
    assert cmd[0] == host and model in cmd
    assert not {'--print', '-p', 'exec', '--approve'}.intersection(cmd)
    assert not {'ANTHROPIC_API_KEY','OPENAI_API_KEY','OPENCODE_CONFIG'}.intersection(env)
    if host == 'pi':
        home = Path(cmd[cmd.index('--agent-dir') + 1])
        assert json.loads((home / 'models.json').read_text())['providers']['forkwing']['baseUrl'] == url + '/v1'
    if host == 'claude':
        assert env['ANTHROPIC_BASE_URL'] == url
    if host == 'codex':
        assert url + '/v1' in ' '.join(cmd)
for version, key, flag in [('1.19.6','provider','--pure'), ('opencode v2.7.0','providers','--standalone')]:
    with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, stdout=version)):
        cmd, env = h.launch('opencode', url, model, [])
    config = json.loads(env['OPENCODE_CONFIG_CONTENT'])
    assert 'run' not in cmd and flag in cmd
    assert ('--model' in cmd) == (key == 'provider')
    assert config['model'] == 'forkwing/' + model
    assert url + '/v1' in json.dumps(config[key]['forkwing'])
assert os.environ['OPENCODE_CONFIG'] == 'old'
`, [url, model], {...process.env, TMPDIR: dir});
  assert.deepEqual(readdirSync(dir), []);
});

// Point these variables at the actual CLIs. No installed login or server is needed.
for (const [key, host, path, ...args] of [
  ['PI', 'pi', 'chat/completions', '--print'],
  ['OPENCODE1', 'opencode', 'chat/completions', 'run'],
  ['OPENCODE2', 'opencode', 'chat/completions', 'run'],
  ['CLAUDE', 'claude', 'messages', '-p'],
  ['CODEX', 'codex', 'responses', 'exec', '--skip-git-repo-check'],
]) {
  const binary = process.env['FW_TEST_' + key];
  test(key + ' answers through loopback', {skip: !binary && 'Set FW_TEST_' + key}, async t => {
    const dir = project(t);
    const work = join(dir, 'work');
    mkdirSync(work);
    mkdirSync(join(dir, 'bin'));
    symlinkSync(resolve(binary), join(dir, 'bin', host));
    const calls = [];
    const url = await fixture(t, (path, body) => calls.push({path, body}));
    const env = {HOME: dir, TMPDIR: dir, PATH: join(dir, 'bin') + ':' + process.env.PATH, LANG: 'en_US.UTF-8',
      SHELL: '/bin/bash', HTTP_PROXY: 'http://127.0.0.1:1', HTTPS_PROXY: 'http://127.0.0.1:1'};
    const output = await python(work, `
import subprocess
host, url, *args = sys.argv[1:]
_, model = h.discover(url)
cmd, env = h.launch(host, url, model, args)
sys.exit(subprocess.call(cmd, env=env, timeout=24))
`, [host, url, ...args, 'ping'], env);
    assert.match(output, /pong/);
    assert.deepEqual(calls.map(c => [c.path, c.body.model]), [['/v1/' + path, model]]);
    assert.match(JSON.stringify(calls[0].body), /ping/);
    const names = calls[0].body.tools.map(tool => tool.name || tool.function?.name);
    assert.ok(!names.some(name => ['Agent', 'task', 'subagent', 'spawn_agent', 'websearch', 'webfetch'].includes(name)));
    assert.deepEqual(readdirSync(work), []);
  });
}

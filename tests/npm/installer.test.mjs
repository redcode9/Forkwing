import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const cli = join(root, pkg.bin.forkwing);
function project(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'forkwing-test-'));
  t.after(() => rmSync(cwd, {recursive: true, force: true}));
  return cwd;
}

test('versions and help do not write files', t => {
  const cwd = project(t);
  assert.match(pkg.version, /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/);
  for (const arg of ['--version', '--help']) {
    assert.ok(execFileSync(process.execPath, [cli, arg], {cwd, encoding:'utf8'}).includes('v' + pkg.version));
  }
  assert.ok(!existsSync(join(cwd, '.agents')));
});

test('rejects links and unknown targets', t => {
  const cwd = project(t);
  const outside = project(t);
  symlinkSync(outside, join(cwd, '.agents'), 'junction');
  for (const args of [[], ['install', '--agent', '../other'], ['--force']]) {
    assert.equal(spawnSync(process.execPath, [cli, ...args], {cwd}).status, 1);
  }
  assert.ok(!existsSync(join(outside, 'skills')));
});

test('the plugin for local models is one file and never replaces another', t => {
  const cwd = project(t);
  const add = () => spawnSync(process.execPath, [cli, 'add-local'], {cwd, encoding:'utf8'});
  assert.equal(add().status, 0);
  const file = join(cwd, '.opencode', 'plugins', 'forkwing.js');
  assert.deepEqual(readFileSync(file), readFileSync(join(root, 'skills/forkwing/local/opencode.js')));
  assert.deepEqual(readdirSync(join(cwd, '.opencode'), {recursive:true}).sort(), ['plugins', join('plugins', 'forkwing.js')]);
  writeFileSync(file, 'mine');
  assert.equal(add().status, 1);
  assert.equal(readFileSync(file, 'utf8'), 'mine');
  const linked = project(t);
  symlinkSync(cwd, join(linked, '.opencode'), 'junction');
  assert.equal(spawnSync(process.execPath, [cli, 'add-local'], {cwd: linked}).status, 1);
});

test('packed npm binary installs all targets offline and protects edits', t => {
  const cwd = project(t);
  const env = {...process.env, npm_config_cache: join(cwd,'cache'), npm_config_offline: 'true'};
  const npm = process.env.npm_execpath;
  assert.ok(npm, 'Run with npm test');
  const pack = execFileSync(process.execPath, [npm, 'pack', '--ignore-scripts', '--json',
    '--pack-destination', cwd], {cwd:root, env, encoding:'utf8'});
  const [artifact] = JSON.parse(pack);
  for (const {path} of artifact.files) {
    assert.match(path, /^(?:NOTICE|LICENSE|README\.md|package\.json|bin\/forkwing\.mjs|skills\/forkwing\/.+\.(?:json|py|md)|skills\/forkwing\/local\/opencode\.js)$/);
  }
  const source = join(root, 'skills', 'forkwing');
  const files = readdirSync(source, {recursive:true, withFileTypes:true})
    .filter(entry => entry.isFile() && /\.(md|json|py)$/.test(entry.name))
    .map(entry => join(entry.parentPath, entry.name).slice(source.length + 1));
  assert.ok(files.includes(join('scripts', 'core', 'local.py')));
  const consumer = join(cwd, 'target project');
  mkdirSync(consumer);
  const npx = join(npm, '..', 'npx-cli.js');
  const args = [npx, '--offline', '--yes', '--package=' + join(cwd, artifact.filename), '--', 'forkwing'];
  const options = {cwd:consumer, env, encoding:'utf8'};
  for (const [agent, folder] of [['codex','.agents'], ['claude-code','.claude'], ['opencode','.opencode']]) {
    const install = agent === 'codex' ? args : [...args, 'install', '--agent', agent];
    const said = execFileSync(process.execPath, install, options);
    assert.equal(said.includes('type /forkwing once'), agent === 'claude-code');
    assert.equal(said.includes('start your request with $forkwing'), agent === 'codex');
    const dest = join(consumer, folder, 'skills', 'forkwing');
    // The base installation holds the instructions and two scripts.
    const installed = () => readdirSync(dest, {recursive:true, withFileTypes:true})
      .filter(entry => entry.isFile()).map(entry => join(entry.parentPath, entry.name).slice(dest.length + 1)).sort();
    const same = path => assert.deepEqual(readFileSync(join(dest,path)), readFileSync(join(source,path)));
    const notices = ['NOTICE', 'LICENSE'].filter(name => existsSync(join(root, name)));
    const guides = files.filter(path => path.endsWith('.md'));
    const scripts = ['check.py', 'look.py'].map(name => join('scripts', name));
    assert.deepEqual(installed(), [...guides, ...scripts, ...notices].sort());
    assert.ok(installed().length <= 17);
    [...guides, ...scripts].filter(path => path !== 'SKILL.md').forEach(same);
    // Only Claude Code gets the hook that stops an unfinished round. The instructions stay the same.
    const [, head, body] = readFileSync(join(dest, 'SKILL.md'), 'utf8').split(/^---$/m);
    const [, plainHead, plainBody] = readFileSync(join(source, 'SKILL.md'), 'utf8').split(/^---$/m);
    assert.equal(body, plainBody);
    assert.ok(head.startsWith(plainHead));
    if (agent === 'claude-code') {
      const hook = head.match(/command: (.*)/)[1];
      const stop = env => spawnSync('sh', ['-c', hook], {env: {...process.env, ...env}, input: '{}'}).status;
      assert.equal(stop({CLAUDE_PROJECT_DIR: consumer}), 0);
      assert.equal(stop({CLAUDE_PROJECT_DIR: cwd}), 0); // a deleted skill must not keep anybody at work
    }
    assert.equal(head.length > plainHead.length, agent === 'claude-code');
    const helpers = [...args, 'add-helpers', '--agent', agent];
    execFileSync(process.execPath, helpers, options);
    assert.deepEqual(installed(), [...files, ...notices].sort());
    files.filter(path => path !== 'SKILL.md').forEach(same);
    assert.equal(spawnSync(process.execPath, helpers, options).status, 1);
    assert.deepEqual(readFileSync(join(dest, 'NOTICE')), readFileSync(join(root, 'NOTICE')));
    const skill = join(dest,'SKILL.md');
    writeFileSync(skill, 'my changes');
    assert.equal(spawnSync(process.execPath, install, options).status, 1);
    assert.equal(readFileSync(skill,'utf8'), 'my changes');
  }
  assert.ok(!existsSync(join(consumer,'package.json')));
  assert.ok(!existsSync(join(consumer,'node_modules')));
});

test('helpers never replace files and recover from an interruption', t => {
  const cwd = project(t);
  const run = (...args) => spawnSync(process.execPath, [cli, ...args], {cwd, encoding:'utf8'});
  const dest = join(cwd, '.agents', 'skills', 'forkwing');
  assert.equal(run('add-helpers').status, 1);
  assert.ok(!existsSync(join(cwd, '.agents')));
  assert.equal(run().status, 0);
  writeFileSync(join(dest, 'SKILL.md'), 'my changes');
  writeFileSync(join(dest, 'scripts', 'check.py'), 'my check');
  writeFileSync(join(dest, 'scripts', 'look.py'), 'my look');
  // An interrupted run or the user left one of the folders behind.
  mkdirSync(join(dest, 'profiles'));
  writeFileSync(join(dest, 'profiles', 'mine.json'), '{}');
  const added = run('add-helpers');
  assert.equal(added.status, 0);
  assert.match(added.stdout, /Kept your existing profiles/);
  assert.equal(readFileSync(join(dest, 'SKILL.md'), 'utf8'), 'my changes');
  assert.deepEqual(readdirSync(join(dest, 'profiles')), ['mine.json']);
  assert.ok(existsSync(join(dest, 'scripts', 'migrate.py')));
  assert.equal(readFileSync(join(dest, 'scripts', 'check.py'), 'utf8'), 'my check');
  assert.equal(readFileSync(join(dest, 'scripts', 'look.py'), 'utf8'), 'my look');
  assert.ok(existsSync(join(dest, 'schemas', 'plan.schema.json')));
  assert.deepEqual(readdirSync(join(cwd, '.agents', 'skills')), ['forkwing']);
  rmSync(dest, {recursive: true});
  symlinkSync(project(t), dest, 'junction');
  const linked = run('add-helpers');
  assert.equal(linked.status, 1);
  assert.match(linked.stderr, /real directory/);
});

test('an interrupted installation leaves no second skill to discover', t => {
  const cwd = project(t);
  const stop = "import fs from 'node:fs'; import { syncBuiltinESMExports } from 'node:module';" +
    "fs.renameSync = () => process.kill(process.pid, 'SIGKILL'); syncBuiltinESMExports();";
  const hook = join(cwd, 'stop.mjs');
  writeFileSync(hook, stop);
  const killed = spawnSync(process.execPath, ['--import', pathToFileURL(hook).href, cli], {cwd});
  assert.notEqual(killed.status, 0);
  assert.deepEqual(readdirSync(join(cwd, '.agents', 'skills')), []);
  assert.equal(spawnSync(process.execPath, [cli], {cwd}).status, 0);
});

test('README commands point to the installed skill and preserve an existing project', t => {
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  const rows = [...readme.matchAll(/^\| ([^|]+) \| `npx forkwing@latest([^`]*)`[^|]*\| `([^`]+SKILL\.md)` \|$/gm)];
  const commands = rows.map(([line, host, flags]) => [line, host, flags]);
  const targets = new Map(rows.map(([, host, , path]) => [host, path]));
  assert.deepEqual(commands.map(([, host]) => host).sort(), ['Claude Code', 'Codex', 'OpenCode', 'Pi']);
  assert.equal(new Set(targets.values()).size, 3);
  for (const [, host, flags] of commands) {
    const path = targets.get(host);
    const cwd = project(t);
    const manifest = join(cwd, 'package.json');
    writeFileSync(manifest, '{"private":true}');
    execFileSync(process.execPath, [cli, ...flags.split(' ').filter(Boolean)], {cwd});
    assert.match(readFileSync(join(cwd, path), 'utf8'), /^name: forkwing$/m);
    assert.equal(readFileSync(manifest, 'utf8'), '{"private":true}');
  }
});

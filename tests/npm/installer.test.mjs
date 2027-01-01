import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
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

test('packed npm binary installs all targets offline and protects edits', t => {
  const cwd = project(t);
  const env = {...process.env, npm_config_cache: join(cwd,'cache'), npm_config_offline: 'true'};
  const npm = process.env.npm_execpath;
  assert.ok(npm, 'Run with npm test');
  const pack = execFileSync(process.execPath, [npm, 'pack', '--ignore-scripts', '--json',
    '--pack-destination', cwd], {cwd:root, env, encoding:'utf8'});
  const [artifact] = JSON.parse(pack);
  for (const {path} of artifact.files) {
    assert.match(path, /^(?:NOTICE|LICENSE|README\.md|package\.json|bin\/forkwing\.mjs|skills\/forkwing\/.+\.(?:py|md))$/);
  }
  const source = join(root, 'skills', 'forkwing');
  const files = readdirSync(source, {recursive:true, withFileTypes:true})
    .filter(entry => entry.isFile() && /\.(md|py)$/.test(entry.name))
    .map(entry => join(entry.parentPath, entry.name).slice(source.length + 1));
  assert.deepEqual(files.filter(path => path.endsWith('.py')).sort(),
    ['scripts/check.py', 'scripts/local.py', 'scripts/local_hosts.py', 'scripts/look.py', 'scripts/steps.py']);
  assert.deepEqual(artifact.files.map(f => f.path).filter(path => path.startsWith('skills/')).sort(),
    files.map(path => 'skills/forkwing/' + path).sort());
  const consumer = join(cwd, 'target project');
  mkdirSync(consumer);
  const npx = join(npm, '..', 'npx-cli.js');
  const args = [npx, '--offline', '--yes', '--package=' + join(cwd, artifact.filename), '--', 'forkwing'];
  const options = {cwd:consumer, env, encoding:'utf8'};
  const relay = execFileSync(process.execPath, [...args, '--local', 'pi', '--help'], options);
  assert.match(relay, /--upstream/);
  assert.deepEqual(readdirSync(consumer), []);
  for (const [agent, folder] of [['codex','.agents'], ['claude-code','.claude'], ['opencode','.opencode']]) {
    const install = agent === 'codex' ? args : [...args, 'install', '--agent', agent];
    const said = execFileSync(process.execPath, install, options);
    assert.equal(said.includes('Start with /forkwing'), agent === 'claude-code');
    assert.equal(said.includes('Start with $forkwing'), agent === 'codex');
    const dest = join(consumer, folder, 'skills', 'forkwing');
    const installed = () => readdirSync(dest, {recursive:true, withFileTypes:true})
      .filter(entry => entry.isFile()).map(entry => join(entry.parentPath, entry.name).slice(dest.length + 1)).sort();
    const same = path => assert.deepEqual(readFileSync(join(dest,path)), readFileSync(join(source,path)));
    const notices = ['NOTICE', 'LICENSE'].filter(name => existsSync(join(root, name)));
    const selected = files.filter(path => !path.startsWith('references/hosts/') ||
      ['generic', agent].some(host => path.endsWith('/' + host + '.md')));
    const guides = selected.filter(path => path.endsWith('.md'));
    const scripts = ['check.py', 'local.py', 'local_hosts.py', 'look.py', 'steps.py'].map(name => join('scripts', name));
    assert.deepEqual(installed(), ['installed.json', ...guides, ...scripts, ...notices].sort());
    assert.ok(installed().length <= 17);
    [...guides, ...scripts].filter(path => path !== 'SKILL.md').forEach(same);
    // Only Claude Code reads a hook from the skill itself.
    const guide = readFileSync(join(dest, 'SKILL.md'));
    assert.ok(guide.length <= 6144 && guide.toString().split('\n').length <= 150);
    if (agent === 'codex') assert.ok(!existsSync(join(consumer, gates[agent])));
    if (agent === 'opencode') { // the note for local models, without the reminder
      const added = readFileSync(join(consumer, gates[agent]), 'utf8');
      assert.match(added, /local\.py/);
      assert.doesNotMatch(added, /--gate/);
    }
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
    assert.deepEqual(readFileSync(join(dest, 'NOTICE')), readFileSync(join(root, 'NOTICE')));
    const skill = join(dest,'SKILL.md');
    writeFileSync(skill, 'my changes');
    assert.equal(spawnSync(process.execPath, install, options).status, 1);
    assert.equal(readFileSync(skill,'utf8'), 'my changes');
  }
  assert.ok(!existsSync(join(consumer,'package.json')));
  assert.ok(!existsSync(join(consumer,'node_modules')));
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
  const rows = [...readme.matchAll(/^\| ([^|]+) \| `npx forkwing@latest([^`]*)` \| `([^`]+)` \|$/gm)];
  const commands = rows.map(([line, host, flags]) => [line, host, flags]);
  assert.deepEqual(Object.fromEntries(rows.map(([, host, , start]) => [host, start])),
    {'Claude Code': '/forkwing', Codex: '$forkwing', OpenCode: '@forkwing', Pi: '/skill:forkwing'});
  // The page names no folders. The installer has to know them.
  const targets = new Map([['Claude Code', '.claude'], ['Codex', '.agents'], ['OpenCode', '.opencode'], ['Pi', '.agents']]
    .map(([host, folder]) => [host, folder + '/skills/forkwing/SKILL.md']));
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

const gates = {
  codex: '.codex/hooks.json',
  opencode: '.opencode/plugins/forkwing.js',
  pi: '.pi/extensions/forkwing.js',
};

test('project gates are optional, named, and never replace files or follow links', t => {
  for (const [agent, file] of Object.entries(gates)) {
    const cwd = project(t);
    if (agent === 'codex') execFileSync('git', ['init', '-q'], {cwd});
    const countFiles = () => readdirSync(cwd, {recursive:true, withFileTypes:true}).filter(e => e.isFile()).length;
    const before = countFiles();
    const target = join(cwd, file);
    const skill = join(cwd, agent === 'opencode' ? '.opencode' : '.agents', 'skills/forkwing');
    const install = () => spawnSync(process.execPath, [cli, '--agent', agent, '--gate'], {cwd, encoding:'utf8'});
    const parent = join(target, '..');
    mkdirSync(parent, {recursive:true});
    writeFileSync(target, 'mine');
    assert.equal(install().status, 1);
    assert.equal(readFileSync(target, 'utf8'), 'mine');
    assert.ok(!existsSync(skill));
    rmSync(parent, {recursive:true});
    const outside = project(t);
    symlinkSync(outside, parent, 'junction');
    assert.equal(install().status, 1);
    assert.deepEqual(readdirSync(outside), []);
    rmSync(parent);
    const result = install();
    assert.equal(result.status, 0, result.stderr);
    assert.ok(result.stdout.includes(file));
    if (agent === 'codex') assert.match(result.stdout, /\/hooks/);
    assert.ok(countFiles() - before <= 17);
    assert.ok(existsSync(join(skill, 'SKILL.md')));
    assert.ok(readFileSync(target, 'utf8').includes('--gate'));
    rmSync(target);
    assert.ok(existsSync(join(skill, 'scripts/check.py')));
  }
});

test('a local model gets a note with its tasks in Pi and OpenCode, with and without the gate', async t => {
  for (const agent of ['pi', 'opencode']) for (const gate of [[], ['--gate']]) {
    const cwd = realpathSync(project(t));
    mkdirSync(join(cwd, 'tickets'));
    for (const n of [1, 2]) writeFileSync(join(cwd, `tickets/${n}.md`), 'Add ' + n);
    runCLI(cwd, '--agent', agent, ...gate);
    writeFileSync(join(cwd, 'package.json'), '{"type":"module"}');
    const adapter = (await import(join(cwd, gates[agent]))).default;
    const ask = async (baseUrl, text) => {
      const hooks = {};
      if (agent === 'pi') {
        adapter({on: (name, run) => { hooks[name] = run; }});
        return (await hooks.input({text, source: 'interactive'}, {cwd, model: {id: 'qwen', baseUrl}}))?.text ?? text;
      }
      await adapter.setup({
        session: {hook: async (name, run) => { hooks[name] = run; }, get: async () => ({location: {directory: cwd}})},
        provider: {get: async () => ({data: {settings: {baseURL: baseUrl}}})},
      });
      for (let step = 0; step < 2; step++) {
        const messages = [{id: 'm', role: 'user', content: [{type: 'text', text}]}, {role: 'assistant', content: []}];
        await hooks.context({sessionID: 's', model: {id: 'qwen', providerID: 'p'}, messages});
        if (step) return messages[0].content[0].text;
      }
    };
    assert.equal(await ask('http://localhost:8080/v1', 'Do tickets/'), 'Do tickets/'); // no commit to go back to
    execFileSync('git', ['init', '-q'], {cwd});
    execFileSync('git', ['-c', 'user.name=x', '-c', 'user.email=x@example.org', 'commit', '-q', '--allow-empty', '-m', 'Start'], {cwd});
    const said = await ask('http://localhost:8080/v1', 'Do tickets/');
    assert.match(said, new RegExp(`^Do tickets/\\n[^]*local.py run ${agent} --upstream http://localhost:8080 --model qwen`));
    assert.equal(await ask('https://api.example.com/v1', 'Do tickets/'), 'Do tickets/');
    assert.equal(await ask('http://localhost:8080/v1', 'Explain this.'), 'Explain this.');
  }
});

test('installed Stop commands pass the event to the gate and stay silent without tools', t => {
  for (const agent of ['codex', 'claude-code']) {
    const root = join(project(t), 'a project');
    const cwd = join(root, 'sub');
    mkdirSync(cwd, {recursive:true});
    execFileSync('git', ['init', '-q'], {cwd:root});
    execFileSync(process.execPath, [cli, '--agent', agent, '--gate'], {cwd:root});
    const hook = agent === 'codex'
      ? JSON.parse(readFileSync(join(root, gates.codex))).hooks.Stop[0].hooks[0].command
      : readFileSync(join(root, '.claude/skills/forkwing/SKILL.md'), 'utf8').match(/command: (.*)/)[1];
    const stop = (blocked, active = false, PATH = process.env.PATH) => {
      const input = JSON.stringify({cwd, hook_event_name:'Stop', stop_hook_active:active});
      const run = spawnSync('/bin/sh', ['-c', hook], {cwd, input, encoding:'utf8',
        env:{...process.env, CLAUDE_PROJECT_DIR:root, PATH}});
      assert.equal(run.status, blocked ? 2 : 0, run.stderr);
      assert.equal(run.stdout, '');
      if (blocked) {
        assert.match(run.stderr, /nobody tested all changes together/);
        assert.ok(!run.stderr.includes(homedir()) && !run.stderr.includes(root));
        const folder = agent === 'codex' ? '.agents' : '.claude';
        const script = `../${folder}/skills/forkwing/scripts/check.py`;
        assert.ok(run.stderr.includes(`python3 ${script} --all`));
        assert.ok(existsSync(join(cwd, script)));
      } else assert.equal(run.stderr, '');
    };
    stop(false);
    const host = agent === 'codex' ? '.agents' : '.claude';
    const marker = join(root, '.git/forkwing/01.open');
    const task = () => assert.equal(checkInstall(root, host, '--task', '01', 'true').status, 0);
    task();
    for (const tool of ['python3', 'git']) {
      const bin = project(t);
      const exe = execFileSync('/bin/sh', ['-c', 'command -v ' + tool], {encoding:'utf8'}).trim();
      symlinkSync(exe, join(bin, tool));
      stop(false, false, bin);
    }
    assert.ok(existsSync(marker));
    stop(true);
    stop(false);
    task();
    stop(false, true);
    assert.ok(existsSync(marker));
    assert.equal(checkInstall(root, host, '--all').status, 0);
    stop(false);
  }
});

test('Codex --gate requires the Git root before writing files', t => {
  const root = project(t);
  const cwd = join(root, 'sub');
  mkdirSync(cwd);
  for (const init of [false, true]) {
    if (init) execFileSync('git', ['init', '-q'], {cwd:root});
    const result = spawnSync(process.execPath, [cli, '--gate'], {cwd, encoding:'utf8'});
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Git checkout root/);
    assert.deepEqual(readdirSync(cwd), []);
  }
});

test('Codex refuses a nested checkout, a mismatched event and redirected scripts', t => {
  const root = project(t);
  const nested = join(root, 'nested');
  mkdirSync(nested);
  for (const cwd of [root, nested]) execFileSync('git', ['init', '-q'], {cwd});
  execFileSync(process.execPath, [cli, '--gate'], {cwd:root});
  const hook = JSON.parse(readFileSync(join(root, gates.codex))).hooks.Stop[0].hooks[0].command;
  assert.ok(!hook.includes(root));
  const script = '.agents/skills/forkwing/scripts/check.py';
  const other = join(nested, script);
  mkdirSync(join(other, '..'), {recursive:true});
  writeFileSync(other, 'raise SystemExit("wrong script")');
  const marker = join(nested, '.git/forkwing/01.open');
  mkdirSync(join(marker, '..'));
  writeFileSync(marker, '""');
  function silent(cwd, eventDir, active = false) {
    const input = JSON.stringify({cwd:eventDir, stop_hook_active:active});
    const result = spawnSync('/bin/sh', ['-c', hook], {cwd, input, encoding:'utf8'});
    assert.deepEqual([result.status, result.stdout, result.stderr], [0, '', '']);
    assert.ok(existsSync(marker));
  }
  silent(nested, nested);
  silent(nested, nested, true);
  silent(root, nested);
  rmSync(join(root, script));
  symlinkSync(other, join(root, script));
  silent(root, root);
});

test('only a finished lead gets the reminder, once per run', async t => {
  for (const agent of ['pi', 'opencode']) {
    const cwd = project(t);
    writeFileSync(join(cwd, 'package.json'), '{"type":"module"}');
    execFileSync('git', ['init', '-q'], {cwd});
    execFileSync(process.execPath, [cli, '--gate', '--agent', agent], {cwd});
    const {default: plugin} = await import(pathToFileURL(join(cwd, gates[agent])));
    const events = {};
    const on = (name, handler) => { events[name] = handler; };
    const host = agent === 'pi' ? '.agents' : '.opencode';
    const marker = join(cwd, '.git/forkwing/01.open');
    const task = () => assert.equal(checkInstall(cwd, host, '--task', '01', 'true').status, 0);
    task();
    let finish, next;
    if (agent === 'pi') {
      plugin({on});
      const settle = outcome => events.agent_before_settle({outcome, entries:[]}, {cwd});
      assert.equal(await settle('error'), undefined);
      assert.equal(await settle('aborted'), undefined);
      finish = async () => {
        const result = await settle('completed');
        if (result?.continue) return result.entries[0].content;
      };
      next = events.agent_settled;
    } else {
      let note;
      await plugin.setup({session:{
        hook:on,
        get:({sessionID}) => ({parentID:sessionID === 'child' ? 'lead' : null, location:{directory:cwd}}),
        synthetic:({text}) => { note = text; },
      }});
      const idle = events['experimental.idle'];
      await idle({sessionID:'child', background:[]});
      await idle({sessionID:'lead', background:[{}]});
      assert.equal(note, undefined);
      finish = async () => {
        note = undefined;
        await idle({sessionID:'lead', background:[]});
        return note;
      };
      next = () => events['experimental.step']({sessionID:'lead', first:true});
    }
    assert.ok(existsSync(marker));
    assert.match(await finish(), /nobody tested all changes together/);
    task();
    assert.equal(await finish(), undefined);
    assert.ok(existsSync(marker));
    await next();
    assert.match(await finish(), /nobody tested all changes together/);
    assert.ok(!existsSync(marker));
    await next();
    task();
    assert.equal(checkInstall(cwd, host, '--all').status, 0);
    assert.equal(await finish(), undefined);
  }
});

const starts = {codex:'$forkwing', 'claude-code':'/forkwing', opencode:'@forkwing', pi:'/skill:forkwing'};
function runCLI(cwd, ...args) {
  return execFileSync(process.execPath, [cli, ...args], {cwd, encoding:'utf8'});
}

test('show the first words for each host and offer Claude without hooks', t => {
  for (const [agent, start] of Object.entries(starts)) {
    const cwd = project(t);
    const out = runCLI(cwd, '--agent', agent);
    assert.ok(out.includes('Start with ' + start), out);
    assert.equal(existsSync(join(cwd, 'AGENTS.md')), false);
  }
});

test('Claude without hooks', t => {
  const cwd = project(t);
  const out = runCLI(cwd, '--agent', 'claude-code', '--no-gate');
  assert.doesNotMatch(out, /Stop hook/);
  assert.doesNotMatch(readFileSync(join(cwd, '.claude/skills/forkwing/SKILL.md'), 'utf8'), /hooks:/);
  runCLI(cwd, '--remove', '--agent', 'claude-code', '--no-gate');
  assert.ok(!existsSync(join(cwd, '.claude/skills/forkwing')));
});

test('Codex hint is opt-in and reversible, even without a final newline', t => {
  for (const before of [null, '', 'Keep this', 'Keep this\r\n']) {
    const cwd = project(t);
    const file = join(cwd, 'AGENTS.md');
    if (before !== null) writeFileSync(file, before);
    runCLI(cwd, '--hint');
    assert.match(readFileSync(file, 'utf8'), /\$forkwing.*tasks/);
    runCLI(cwd, '--remove', '--hint');
    assert.equal(existsSync(file) ? readFileSync(file, 'utf8') : null, before);
  }
  const cwd = project(t);
  symlinkSync(join(project(t), 'absent'), join(cwd, 'AGENTS.md'));
  assert.equal(spawnSync(process.execPath, [cli, '--hint'], {cwd}).status, 1);
  assert.ok(!existsSync(join(cwd, '.agents/skills/forkwing')));
});

test('remove only installed files, including optional gates', t => {
  for (const agent of Object.keys(starts)) {
    const cwd = project(t);
    execFileSync('git', ['init', '-q'], {cwd});
    const args = ['--agent', agent, '--gate'];
    const dest = join(cwd, agent === 'opencode' ? '.opencode' : agent === 'claude-code' ? '.claude' : '.agents', 'skills/forkwing');
    runCLI(cwd, ...args);
    writeFileSync(join(dest, 'mine'), 'keep');
    writeFileSync(join(dest, 'SKILL.md'), 'edited');
    const out = runCLI(cwd, '--remove', ...args);
    for (const word of ['Kept', 'SKILL.md', '.git/forkwing', 'fw-check-', 'fw-tasks-']) assert.ok(out.includes(word), out);
    assert.deepEqual(readdirSync(dest).sort(), ['SKILL.md', 'mine']);
    assert.equal(readFileSync(join(dest, 'SKILL.md'), 'utf8'), 'edited');
    if (gates[agent]) assert.ok(!existsSync(join(cwd, gates[agent])));
  }
});

// 1.12.1 recorded the files actually installed, including any later additions.
function oldInstall(cwd, extra = []) {
  const skill = '.agents/skills/forkwing';
  const dest = join(cwd, skill);
  const digest = data => createHash('sha256').update(data).digest('hex');
  const record = {agent:'codex', version:'1.12.1', dirs:['.agents', '.agents/skills'], files:{}};
  for (const name of ['SKILL.md', 'references/toolkit.md', 'scripts/check.py', 'scripts/look.py', ...extra]) {
    const path = join(skill, name);
    mkdirSync(join(cwd, path, '..'), {recursive:true});
    writeFileSync(join(cwd, path), 'old ' + name);
    record.files[path] = digest('old ' + name);
  }
  const checksum = digest(JSON.stringify(record));
  writeFileSync(join(dest, 'installed.json'), JSON.stringify({...record, checksum}) + '\n');
  return dest;
}

test('upgrade from 1.12.1 by removing and reinstalling', t => {
  const cwd = project(t);
  const dest = oldInstall(cwd);
  runCLI(cwd, '--remove');
  assert.ok(!existsSync(dest));
  runCLI(cwd);
  assert.equal(JSON.parse(readFileSync(join(dest, 'installed.json'))).version, pkg.version);
  for (const path of ['SKILL.md', 'scripts/check.py', 'scripts/look.py']) {
    assert.deepEqual(readFileSync(join(dest, path)), readFileSync(join(root, 'skills/forkwing', path)));
  }
});

test('remove and upgrade keep edits and unknown files even if listed in a valid record', t => {
  const cwd = project(t);
  const extra = ['profiles/aliases.json', 'schemas/plan.schema.json', 'scripts/core/models.py',
    'scripts/recovery/journal.py', 'scripts/local.py', 'scripts/local_hosts.py', 'scripts/migrate.py'];
  const dest = oldInstall(cwd, [...extra, 'scripts/core/mine.py', 'references/mine.md']);
  writeFileSync(join(dest, 'scripts/core/models.py'), 'edited');
  writeFileSync(join(dest, 'scripts/check.py'), 'my check');
  writeFileSync(join(dest, 'scripts/look.py'), 'my look');
  writeFileSync(join(dest, 'mine'), 'keep');
  runCLI(cwd, '--remove');
  const kept = ['mine', 'references/mine.md', 'scripts/check.py', 'scripts/core/mine.py', 'scripts/core/models.py', 'scripts/look.py'];
  const remaining = readdirSync(dest, {recursive:true, withFileTypes:true})
    .filter(e => e.isFile()).map(e => join(e.parentPath, e.name).slice(dest.length + 1));
  assert.deepEqual(remaining.sort(), kept);
  assert.equal(spawnSync(process.execPath, [cli], {cwd}).status, 1);
  const backup = join(cwd, 'backup');
  renameSync(dest, backup);
  runCLI(cwd);
  assert.deepEqual(kept.map(path => readFileSync(join(backup, path), 'utf8')),
    ['keep', 'old references/mine.md', 'my check', 'old scripts/core/mine.py', 'edited', 'my look']);
  for (const path of extra) assert.equal(existsSync(join(dest, path)), /local/.test(path), path);
  execFileSync('python3', [join(dest, 'scripts/check.py'), 'true'], {cwd});
});

test('keep an edited gate and never follow a replaced scripts folder', t => {
  const cwd = project(t);
  const args = ['--agent', 'pi', '--gate'];
  runCLI(cwd, ...args);
  const scripts = join(cwd, '.agents/skills/forkwing/scripts');
  const outside = project(t);
  writeFileSync(join(outside, 'check.py'), readFileSync(join(scripts, 'check.py')));
  rmSync(scripts, {recursive:true});
  symlinkSync(outside, scripts);
  writeFileSync(join(cwd, gates.pi), 'mine');
  const out = runCLI(cwd, ...args, '--remove');
  assert.ok(out.includes(gates.pi));
  assert.equal(readFileSync(join(cwd, gates.pi), 'utf8'), 'mine');
  assert.ok(existsSync(join(outside, 'check.py')));
});

// The shipped checker compares tracked files with Git, including installed hooks.
function trackInstall(cwd) {
  execFileSync('git', ['add', '-f', '.'], {cwd});
  execFileSync('git', ['-c', 'user.name=fixture', '-c', 'user.email=fixture', '-c', 'core.hooksPath=/dev/null',
    'commit', '-qm', 'Installed files'], {cwd});
}

for (const [agent, file] of Object.entries(gates)) {
  test(agent + ' tracked gate only counts against --allow after an edit', t => {
    const cwd = project(t);
    execFileSync('git', ['init', '-q'], {cwd});
    runCLI(cwd, '--agent', agent, '--gate');
    trackInstall(cwd);
    const script = join(agent === 'opencode' ? '.opencode' : '.agents', 'skills/forkwing/scripts/check.py');
    writeFileSync(join(cwd, 'test_label.py'), 'import unittest\nclass Test(unittest.TestCase):\n def test_one(self): pass\n');
    const check = (...args) => spawnSync('python3', [script, '--serial', ...args],
      {cwd, env:{...process.env, TMPDIR:projectTemp}, encoding:'utf8'});
    const projectTemp = project(t);
    const task = () => assert.equal(check('--task', '1', 'python3 -m unittest test_label').status, 0);
    const all = () => check('--all', '--allow', 'test_label.py');
    task();
    const clean = all();
    assert.equal(clean.status, 0, clean.stdout);
    task();
    writeFileSync(join(cwd, file), 'edited');
    const edited = all();
    assert.equal(edited.status, 1);
    assert.ok(edited.stdout.includes('Outside --allow (1): ' + file));
    if (agent === 'pi') {
      rmSync(join(cwd, file));
      assert.ok(all().stdout.includes('Outside --allow (1): ' + file));
    }
    if (agent === 'codex') {
      writeFileSync(join(cwd, '.git/info/exclude'), '.codex/\n');
      assert.ok(all().stdout.includes('Outside --allow (1): ' + file));
    }
  });
}

function checkInstall(cwd, host, ...args) {
  const script = join(host, 'skills/forkwing/scripts/check.py');
  const result = spawnSync('python3', [script, '--serial', ...args], {cwd, encoding:'utf8',
    env:{...process.env, TMPDIR:join(cwd, '.git')}});
  assert.equal(result.stderr, '');
  return result;
}

test('the next check sees a tracked gate edited by a command', t => {
  const cwd = project(t);
  execFileSync('git', ['init', '-q'], {cwd});
  runCLI(cwd, '--gate', '--hint');
  trackInstall(cwd);
  assert.equal(checkInstall(cwd, '.agents', '--task', '1', 'echo edited > ' + gates.codex).status, 0);
  const result = checkInstall(cwd, '.agents', '--all', '--allow', 'src');
  assert.match(result.stdout, /Outside --allow \(1\): .codex\/hooks.json/);
  assert.equal(result.status, 1);
});

test('the Claude Stop hook is part of the checked skill', t => {
  const cwd = project(t);
  execFileSync('git', ['init', '-q'], {cwd});
  runCLI(cwd, '--agent', 'claude-code');
  trackInstall(cwd);
  const path = join(cwd, '.claude/skills/forkwing/SKILL.md');
  writeFileSync(path, readFileSync(path, 'utf8').replace('timeout: 30', 'timeout: 90'));
  const result = checkInstall(cwd, '.claude', '--allow', 'src', 'true');
  assert.match(result.stdout, /Outside --allow \(1\): .claude\/skills\/forkwing\/SKILL.md/);
  assert.equal(result.status, 1);
});

test('OpenCode paths start at the installation directory', t => {
  const cwd = project(t);
  execFileSync('git', ['init', '-q'], {cwd});
  const sub = join(cwd, 'app');
  mkdirSync(sub);
  runCLI(sub, '--agent', 'opencode', '--gate');
  trackInstall(cwd);
  const check = () => checkInstall(cwd, 'app/.opencode', '--allow', 'src', 'true');
  assert.match(check().stdout, /Changed \(0\)/);
  rmSync(join(sub, gates.opencode));
  assert.ok(check().stdout.includes('Outside --allow (1): app/' + gates.opencode));
});

test('both hosts see tracked edits to the Codex hint', t => {
  const cwd = project(t);
  execFileSync('git', ['init', '-q'], {cwd});
  runCLI(cwd, '--gate', '--hint');
  runCLI(cwd, '--agent', 'claude-code');
  trackInstall(cwd);
  const check = host => checkInstall(cwd, host, '--allow', 'src', 'true').stdout;
  for (const host of ['.agents', '.claude']) assert.match(check(host), /Changed \(0\)/);
  writeFileSync(join(cwd, 'AGENTS.md'), 'edited');
  assert.match(check('.claude'), /Outside --allow \(1\): AGENTS.md/);
  const {files} = JSON.parse(readFileSync(join(cwd, '.agents/skills/forkwing/installed.json')));
  for (const path of ['AGENTS.md', gates.codex, '.agents/skills/forkwing/SKILL.md']) assert.ok(files[path]);
});

test('the offline example pins one tarball and names the new options', () => {
  const guide = readFileSync(join(root, 'docs/install.md'), 'utf8');
  const command = guide.match(/echo "([a-f0-9]{64})  (forkwing-[\d.]+\.tgz)" \| shasum -a 256 -c -/);
  assert.ok(command);
  assert.ok(guide.includes('/releases/download/v' + command[2].slice(9, -4) + '/' + command[2]));
  for (const flag of ['--offline', '--remove', '--hint', '--no-gate']) assert.ok(guide.includes(flag), flag);
});

test('remove preserves later edits to AGENTS.md and refuses a changed record', t => {
  const cwd = project(t);
  const agents = join(cwd, 'AGENTS.md');
  runCLI(cwd, '--hint');
  writeFileSync(agents, 'edited');
  assert.match(runCLI(cwd, '--remove'), /Kept.*AGENTS.md/);
  assert.equal(readFileSync(agents, 'utf8'), 'edited');
  runCLI(cwd);
  const dest = join(cwd, '.agents/skills/forkwing');
  writeFileSync(join(dest, 'installed.json'), '{}');
  assert.equal(spawnSync(process.execPath, [cli, '--remove'], {cwd}).status, 1);
  assert.ok(existsSync(join(dest, 'SKILL.md')));
});

test('remove only empty directories that this install created', t => {
  const cwd = project(t);
  mkdirSync(join(cwd, '.agents'));
  runCLI(cwd, '--agent', 'pi', '--gate');
  runCLI(cwd, '--agent', 'pi', '--remove');
  assert.deepEqual(readdirSync(cwd), ['.agents']);
  assert.deepEqual(readdirSync(join(cwd, '.agents')), []);
  runCLI(cwd, '--agent', 'opencode', '--gate');
  runCLI(cwd, '--agent', 'opencode', '--remove');
  assert.deepEqual(readdirSync(cwd), ['.agents']);
});

test('Codex gate with a hint stays within the file limit', t => {
  const cwd = project(t);
  execFileSync('git', ['init', '-q'], {cwd});
  const files = () => readdirSync(cwd, {recursive:true, withFileTypes:true}).filter(e => e.isFile()).length;
  const before = files();
  runCLI(cwd, '--hint', '--gate');
  assert.ok(files() - before <= 17);
  runCLI(cwd, '--remove', '--hint', '--gate');
  assert.equal(files(), before);
});

test('do not follow a new link in place of the hint file on removal', t => {
  const cwd = project(t);
  const other = join(project(t), 'other');
  const agents = join(cwd, 'AGENTS.md');
  runCLI(cwd, '--hint');
  writeFileSync(other, readFileSync(agents));
  rmSync(agents);
  symlinkSync(other, agents);
  assert.match(runCLI(cwd, '--remove'), /Kept.*AGENTS.md/);
  assert.ok(existsSync(other) && existsSync(agents));
  assert.ok(!existsSync(join(cwd, '.agents')));
});

#!/usr/bin/env node
import { chmodSync, constants, rmdirSync, cpSync, linkSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const { version } = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const targets = new Map([
  ['codex', '.agents'],
  ['pi', '.agents'],
  ['claude-code', '.claude'],
  ['opencode', '.opencode'],
]);
const help = `Forkwing v${version}
Usage: forkwing [install] [--agent codex|claude-code|opencode|pi] [--gate|--no-gate] [--hint] [--remove]
       forkwing add-helpers [--agent codex|claude-code|opencode|pi]
       forkwing --local pi|opencode|claude|codex [--upstream URL] [--model NAME] [--think FIRST,LATER|none] [-- host arguments]
       forkwing --version

Run in the target project. The default agent is Codex.
Installs the instructions, check.py and look.py. add-helpers adds the optional Python tools.
--gate runs check.py when the agent finishes. Claude Code includes it unless you use --no-gate.
For Codex, OpenCode 2.7 or Pi 1.11 it adds one project file. Review it before trusting it.
--hint adds one line to AGENTS.md for Codex.
--remove takes out this installation and keeps edited files.
Existing skills and gates are never overwritten.`;
const skill = join(root, 'skills', 'forkwing');
const helpers = ['profiles', 'schemas', 'scripts'];
const scripts = ['check.py', 'look.py', 'local.py', 'local_hosts.py', 'steps.py']; // the scripts of the default installation
// Claude Code reads its Stop hook from the skill itself.
const gate = `hooks:
  Stop:
    - hooks:
        - type: command
          command: f="$CLAUDE_PROJECT_DIR/.claude/skills/forkwing/scripts/check.py"; command -v python3 >/dev/null || exit 0; [ ! -f "$f" ] || python3 -I "$f" --gate
          timeout: 30
`;

// Codex can call a project hook from a different checkout. Pin the path
// without writing a user's home directory into a project file.
const projectHash = createHash('sha256').update(process.cwd()).digest('hex');
const codex = {
  type: 'command', timeout: 30,
  command: `command -v python3 >/dev/null || exit 0
root=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
FORKWING_GATE_ROOT="$root" python3 -I -c '
import hashlib, os, sys
from pathlib import Path
root = Path(os.environ["FORKWING_GATE_ROOT"])
script = root / ".agents/skills/forkwing/scripts/check.py"
if hashlib.sha256(bytes(root)).hexdigest() == "${projectHash}" and script.is_file() and script.resolve() == script:
    os.execv(sys.executable, [sys.executable, "-I", str(script), "--gate"])
'`,
};

// Keep the path relative to the installed adapter, even in a subdirectory.
function runner(folder) {
  return `import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../../${folder}/skills/forkwing/scripts/check.py', import.meta.url));

function gate(cwd) {
  return new Promise(resolve => {
    const child = execFile('python3', ['-I', script, '--gate'], { cwd, timeout: 30000 },
      (error, out, reason) => resolve(error?.code === 2 && reason.startsWith('Forkwing:') && reason.trim()));
    child.stdin.on('error', () => {});
    child.stdin.end(JSON.stringify({ cwd }));
  });
}

`;
}

// A local model gets several tasks one at a time. local.py decides, this only passes the request on.
const started = `function start(pi) {
  pi.on('input', (event, ctx) => new Promise(resolve => {
    if (event.source === 'extension' || !ctx.model?.baseUrl) return resolve();
    const local = fileURLToPath(new URL('../../.agents/skills/forkwing/scripts/local.py', import.meta.url));
    const child = execFile('python3', ['-B', local, 'note'], { cwd: ctx.cwd, timeout: 10000 }, (error, note) =>
      resolve(!error && note ? { action: 'transform', text: event.text + note } : undefined));
    child.stdin.on('error', () => {});
    child.stdin.end(JSON.stringify({ host: 'pi', url: ctx.model.baseUrl, model: ctx.model.id, text: event.text, root: ctx.cwd }));
  }));
}

`;
const starts = {
  pi: ['.pi/extensions/forkwing.js', `import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';

` + started + 'export default start;\n'],
};

const gates = {
  codex: ['.codex/hooks.json', JSON.stringify({ hooks: { Stop: [{ hooks: [codex] }] } }, null, 2) + '\n'],
  pi: ['.pi/extensions/forkwing.js', runner('.agents') + started + `export default function (pi) {
  start(pi);
  let continued = false;
  pi.on('agent_settled', () => { continued = false; });
  pi.on('agent_before_settle', async (event, ctx) => {
    if (continued || event.outcome !== 'completed') return;
    const content = await gate(ctx.cwd);
    if (!content) return;
    continued = true;
    const note = { type: 'custom_message', customType: 'forkwing', content, display: true };
    return { entries: [...event.entries, note], continue: true };
  });
}
`],
  opencode: ['.opencode/plugins/forkwing.js', runner('.opencode') + `export default {
  id: 'forkwing',
  async setup({ session }) {
    const continued = new Set();
    await session.hook('experimental.step', ({ sessionID, first }) => {
      if (first) continued.delete(sessionID);
    });
    await session.hook('experimental.idle', async ({ sessionID, background }) => {
      if (background.length || continued.has(sessionID)) return;
      const info = await session.get({ sessionID });
      if (info.parentID) return;
      const text = await gate(info.location.directory);
      if (!text) return;
      continued.add(sessionID);
      await session.synthetic({ sessionID, text, description: 'Forkwing check' });
    });
  },
};
`],
};

function copy(from, to, types, host, generic = true) {
  cpSync(from, to, {
    recursive: true,
    filter(source) {
      const entry = lstatSync(source);
      if (entry.isSymbolicLink()) throw new Error('Unexpected link in the skill.');
      if (host && source.startsWith(join(from, 'hosts') + '/')) {
        return generic && source.endsWith('/generic.md') || source.endsWith('/' + host + '.md');
      }
      return entry.isDirectory() ? !source.endsWith('__pycache__') : types.test(source);
    },
  });
}

function folder(agent, create, parts = [targets.get(agent), 'skills'], dirs = []) {
  let parent = '';
  for (const component of parts) {
    parent = join(parent, component);
    const current = entry(parent);
    if (!current && create) {
      mkdirSync(parent);
      dirs.push(parent);
    } else if (!current?.isDirectory()) throw new Error(`Expected a real directory at ${parent}`);
    else if (!create) dirs.push(parent);
  }
  return join(process.cwd(), parent);
}

const receipt = 'installed.json';
const skillPath = agent => join(targets.get(agent), 'skills/forkwing');
const hint = 'Use $forkwing for lists of independent tasks that need a joint check.\n';
const digest = data => createHash('sha256').update(data).digest('hex');
const entry = path => lstatSync(path, {throwIfNoEntry:false});

function inventory(dir, files, prefix = '') {
  for (const item of readdirSync(dir, {withFileTypes:true})) {
    const name = join(prefix, item.name);
    const path = join(dir, item.name);
    if (item.isDirectory()) inventory(path, files, name);
    else if (item.isFile()) files[name] = digest(readFileSync(path));
  }
}

function save(dir, record) {
  const data = JSON.stringify(record);
  writeFileSync(join(dir, receipt), JSON.stringify({...record, checksum:digest(data)}) + '\n');
}

function load(dest, agent) {
  const path = join(dest, receipt);
  if (!entry(dest)?.isDirectory() || !entry(path)?.isFile() || entry(path).nlink !== 1)
    throw new Error('No safe Forkwing install record. Check the directory and agent.');
  const raw = readFileSync(path, 'utf8');
  const {checksum, ...record} = JSON.parse(raw);
  if (record.agent !== agent || checksum !== digest(JSON.stringify(record)) || raw !== JSON.stringify({...record, checksum}) + '\n')
    throw new Error('Wrong agent or changed install record. Kept all files.');
  return record;
}

function readHint() {
  const file = entry('AGENTS.md');
  if (file && (!file.isFile() || file.nlink !== 1)) throw new Error('Expected a regular, unlinked AGENTS.md.');
  return file && readFileSync('AGENTS.md');
}

function remove(agent) {
  const dirs = [];
  const dest = join(folder(agent, false, undefined, dirs), 'forkwing');
  const record = load(dest, agent);
  const {files} = record;
  const kept = name => console.log('Kept edited or unknown file: ' + name);
  if (record.hint) {
    const file = entry('AGENTS.md');
    const data = file?.isFile() && file.nlink === 1 && readFileSync('AGENTS.md');
    const suffix = data && data.subarray(record.hint.size).toString();
    if (data && digest(data) === files['AGENTS.md'] && [hint, '\n' + hint].includes(suffix)) {
      if (record.hint.created && !record.hint.size) rmSync('AGENTS.md');
      else writeFileSync('AGENTS.md', data.subarray(0, record.hint.size),
        {flag:constants.O_WRONLY | constants.O_TRUNC | constants.O_NOFOLLOW});
    } else if (file) kept('AGENTS.md');
  }
  const file = gates[agent]?.[0];
  if (file && files[file]) {
    let safe = true;
    try {
      folder(agent, false, file.split('/').slice(0, -1), dirs);
    } catch {
      safe = false;
    }
    if (!safe) kept(file);
    else if (entry(file)?.isFile() && digest(readFileSync(file)) === files[file]) rmSync(file);
    else if (entry(file)) kept(file);
  }

  // Walk the real tree. Never use a path from the record to delete a file.
  function prune(name) {
    const path = join(dest, name);
    for (const item of readdirSync(path, {withFileTypes:true})) {
      const child = join(name, item.name);
      const key = join(skillPath(agent), child);
      const file = join(dest, child);
      if (item.isDirectory()) {
        if (Object.keys(files).some(p => p.startsWith(key + '/'))) prune(child);
        else kept(key);
      } else if (child === receipt) continue;
      else if (item.isFile() && files[key] && digest(readFileSync(file)) === files[key]) rmSync(file);
      else kept(key);
    }
    if (!name) rmSync(join(dest, receipt));
    if (!readdirSync(path).length) rmdirSync(path);
  }
  prune('');
  for (const dir of [...new Set(dirs)].reverse()) {
    if (record.dirs.includes(dir) && !readdirSync(dir).length) rmdirSync(dir);
  }
  console.log('Removed unchanged Forkwing files. Check .git/forkwing, .git/forkwing-models.json, .look/ and temporary fw-check-* logs and fw-tasks-* commands.');
}

function addHelpers(agent) {
  const parent = folder(agent, false);
  const dest = join(parent, 'forkwing');
  const installed = entry(dest);
  if (!installed) throw new Error('Install Forkwing first.');
  if (!installed.isDirectory()) throw new Error(`Expected a real directory at ${dest}`);
  const record = load(dest, agent);
  // A scripts folder that holds nothing but these scripts comes from the default installation.
  const base = name => name === 'scripts' && lstatSync(join(dest, name)).isDirectory()
    && readdirSync(join(dest, name)).every(file => [...scripts, '__pycache__'].includes(file));
  const missing = helpers.filter(name => !lstatSync(join(dest, name), { throwIfNoEntry: false }) || base(name));
  const kept = helpers.filter(name => !missing.includes(name)).join(', ');
  if (!missing.length) throw new Error(`Nothing added. ${dest} already has ${kept}.`);
  const staging = mkdtempSync(join(parent, '..', '.forkwing-'));
  try {
    for (const name of missing) {
      copy(join(skill, name), join(staging, name), /\.(json|py)$/);
      chmodSync(join(staging, name), 0o755); // a read-only package store
      const added = {};
      inventory(join(staging, name), added, join(skillPath(agent), name));
      if (entry(join(dest, name))) {
        // Add siblings without touching the two scripts or local caches.
        for (const file of readdirSync(join(staging, name))) {
          const key = join(name, file);
          if (entry(join(dest, key))) delete added[join(skillPath(agent), key)];
          else renameSync(join(staging, key), join(dest, key));
        }
      } else renameSync(join(staging, name), join(dest, name));
      Object.assign(record.files, added);
      save(dest, record);
    }
  } finally {
    rmSync(staging, { recursive: true, force: true });
  }
  console.log(`Added ${missing.join(', ')} to ${dest}`);
  if (kept) console.log(`Kept your existing ${kept}. Check that it is complete.`);
}

// Staging stays outside skills/, where hosts look for skills.
function install(agent, withGate, addHint) {
  const original = addHint && readHint();
  const append = addHint && !original?.includes(hint.trim()) ? (original?.length && original.at(-1) !== 10 ? '\n' : '') + hint : '';
  if (withGate && agent === 'codex') {
    const git = spawnSync('git', ['rev-parse', '--show-toplevel'], {encoding: 'utf8'});
    if (git.status !== 0 || git.stdout !== process.cwd() + '\n') {
      throw new Error('Run Codex --gate from the Git checkout root so the hook can find check.py. Git must be installed.');
    }
  }
  const dirs = [];
  const parent = folder(agent, true, undefined, dirs);
  const dest = join(parent, 'forkwing');
  if (lstatSync(dest, { throwIfNoEntry: false })) {
    throw new Error(`Already exists: ${dest}. Back it up outside the skills directory before upgrading.`);
  }

  let [file, content] = (withGate ? gates : starts)[agent] || [];
  if (file && !withGate && entry(file)) {
    console.log(`Kept your ${file}. So a local model does not get several tasks one at a time by itself.`);
    file = undefined;
  }
  if (file) {
    console.log(withGate ? `Adding ${file} to run check.py --gate. This can add a model turn. Remove this file to disable it.`
      : `Adding ${file}, so that a local model gets several tasks one at a time. Remove this file to disable it.`);
    if (agent === 'opencode') console.log('Review the plugin before starting OpenCode. It may run without asking.');
    folder(agent, true, file.split('/').slice(0, -1), dirs);
    if (lstatSync(file, { throwIfNoEntry: false })) throw new Error(`Already exists: ${file}. Install without --gate to keep it.`);
  }
  const staging = mkdtempSync(join(parent, '..', '.forkwing-'));
  try {
    const guide = readFileSync(join(skill, 'SKILL.md'), 'utf8');
    const head = guide.indexOf('\n---\n') + 1;
    writeFileSync(join(staging, 'SKILL.md'), withGate && agent === 'claude-code' ? guide.slice(0, head) + gate + guide.slice(head) : guide);
    copy(join(skill, 'references'), join(staging, 'references'), /\.md$/, agent, !(file && append));
    mkdirSync(join(staging, 'scripts'));
    for (const script of scripts) copy(join(skill, 'scripts', script), join(staging, 'scripts', script), /\.py$/);
    for (const name of ['NOTICE', 'LICENSE']) {
      const notice = join(root, name);
      if (lstatSync(notice, { throwIfNoEntry: false })?.isFile()) cpSync(notice, join(staging, name));
    }
    const record = {agent, version, dirs, files:{}};
    inventory(staging, record.files, skillPath(agent));
    if (file) {
      writeFileSync(join(staging, 'gate'), content);
      record.files[file] = digest(content);
    }
    if (append) {
      record.hint = {created:!original, size:original?.length || 0};
      record.files['AGENTS.md'] = digest(Buffer.concat([original || Buffer.alloc(0), Buffer.from(append)]));
    }
    save(staging, record);
    renameSync(staging, dest);
    if (file) {
      // Publish a complete file. A link fails if another installer got there first.
      try {
        linkSync(join(dest, 'gate'), file);
      } catch (error) {
        renameSync(dest, staging);
        throw error;
      }
      rmSync(join(dest, 'gate'));
    }
    if (append) {
      try {
        writeFileSync('AGENTS.md', append, {flag:original ? constants.O_WRONLY | constants.O_APPEND | constants.O_NOFOLLOW : 'wx'});
      } catch (error) {
        if (file) rmSync(file);
        renameSync(dest, staging);
        throw error;
      }
    }
  } catch (error) {
    rmSync(staging, { recursive: true, force: true });
    throw error;
  }
  console.log(`Installed Forkwing v${version} for ${agent} in ${dest}`);
  if (file && agent === 'codex') console.log('Experimental. Review this project and the Stop hook in /hooks. It is bound to this directory.');
  if (file && agent !== 'codex') console.log('Review the project code before trusting it.');
  if (agent === 'codex' && !addHint) console.log('Optional at install: --hint adds one line to AGENTS.md.');
  if (agent === 'claude-code' && withGate) console.log('Review the Stop hook in SKILL.md before trusting it.');
  const start = {codex:'$forkwing', 'claude-code':'/forkwing', opencode:'@forkwing', pi:'/skill:forkwing'};
  console.log('Start with ' + start[agent]);
}

function local(args) {
  const script = join(skill, 'scripts', 'local.py');
  const child = spawn('python3', ['-E', '-s', '-B', script, 'run', ...args], {stdio: 'inherit'});
  child.on('error', error => {
    console.error(error.code === 'ENOENT' ? 'Local runs need Python 3.9 or newer.' : error.message);
    process.exitCode = 1;
  });
  for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) {
    process.on(signal, () => child.kill(signal));
  }
  child.on('exit', (code, signal) => {
    process.exitCode = code ?? ({SIGINT: 130, SIGTERM: 143, SIGHUP: 129}[signal] ?? 1);
  });
}

function main(args) {
  if (args[0] === '--local') return local(args.slice(1));
  if (args.length === 1 && ['--version', '-v'].includes(args[0])) return console.log(`v${version}`);
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) return console.log(help);
  const helpersOnly = args[0] === 'add-helpers';
  if (helpersOnly || args[0] === 'install') args.shift();
  function take(flag) {
    const pos = args.indexOf(flag);
    if (pos >= 0) args.splice(pos, 1);
    return pos >= 0;
  }
  const pos = args.indexOf('--agent');
  const agent = pos < 0 ? 'codex' : args.splice(pos, 2)[1];
  if (!targets.has(agent)) throw new Error(help);
  if (helpersOnly && !args.length) return addHelpers(agent);
  const uninstall = take('--remove'), gate = take('--gate'), off = take('--no-gate'), hint = take('--hint');
  if (args.length || helpersOnly || gate && off || hint && agent !== 'codex') throw new Error(help);
  if (uninstall) return remove(agent);
  install(agent, gate || agent === 'claude-code' && !off, hint);
}

try {
  main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

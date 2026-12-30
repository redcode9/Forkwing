#!/usr/bin/env node
import { chmodSync, cpSync, linkSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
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
Usage: forkwing [install] [--agent codex|claude-code|opencode|pi] [--gate]
       forkwing add-helpers [--agent codex|claude-code|opencode|pi]
       forkwing --version

Run in the target project. The default agent is Codex.
Installs the instructions, check.py and look.py. add-helpers adds the optional Python tools.
--gate runs check.py when the agent finishes. Built in for Claude Code.
For Codex, OpenCode 2.7 or Pi 1.11 it adds one project file. Review it before trusting it.
Existing files are never overwritten.`;
const skill = join(root, 'skills', 'forkwing');
const helpers = ['profiles', 'schemas', 'scripts'];
const scripts = ['check.py', 'look.py']; // the scripts of the default installation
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

const gates = {
  codex: ['.codex/hooks.json', JSON.stringify({ hooks: { Stop: [{ hooks: [codex] }] } }, null, 2) + '\n'],
  pi: ['.pi/extensions/forkwing.js', runner('.agents') + `export default function (pi) {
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

function copy(from, to, types, host) {
  cpSync(from, to, {
    recursive: true,
    filter(source) {
      const entry = lstatSync(source);
      if (entry.isSymbolicLink()) throw new Error('Unexpected link in the skill.');
      if (host && source.startsWith(join(from, 'hosts') + '/')) {
        return source.endsWith('/generic.md') || source.endsWith('/' + host + '.md');
      }
      return entry.isDirectory() ? !source.endsWith('__pycache__') : types.test(source);
    },
  });
}

function folder(agent, create, parts = [targets.get(agent), 'skills']) {
  if (!targets.has(agent)) throw new Error('Unsupported agent. Run forkwing --help.');
  let parent = process.cwd();
  for (const component of parts) {
    parent = join(parent, component);
    const entry = lstatSync(parent, { throwIfNoEntry: false });
    if (!entry && create) mkdirSync(parent);
    else if (!entry?.isDirectory()) throw new Error(`Expected a real directory at ${parent}`);
  }
  return parent;
}

function addHelpers(agent) {
  const parent = folder(agent, false);
  const dest = join(parent, 'forkwing');
  const entry = lstatSync(dest, { throwIfNoEntry: false });
  if (!entry) throw new Error('Install Forkwing first.');
  if (!entry.isDirectory()) throw new Error(`Expected a real directory at ${dest}`);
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
      if (lstatSync(join(dest, name), { throwIfNoEntry: false })) {
        // Keep the installed scripts, which may hold your changes.
        for (const file of scripts.map(script => join('scripts', script))) {
          if (lstatSync(join(dest, file), { throwIfNoEntry: false })) cpSync(join(dest, file), join(staging, file));
        }
        renameSync(join(dest, name), join(staging, 'replaced'));
      }
      renameSync(join(staging, name), join(dest, name));
    }
  } finally {
    rmSync(staging, { recursive: true, force: true });
  }
  console.log(`Added ${missing.join(', ')} to ${dest}`);
  if (kept) console.log(`Kept your existing ${kept}. Check that it is complete.`);
}

// Staging stays outside skills/, where hosts look for skills.
function install(agent, withGate) {
  if (withGate && agent === 'codex') {
    const git = spawnSync('git', ['rev-parse', '--show-toplevel'], {encoding: 'utf8'});
    if (git.status !== 0 || git.stdout !== process.cwd() + '\n') {
      throw new Error('Run Codex --gate from the Git checkout root so the hook can find check.py. Git must be installed.');
    }
  }
  const parent = folder(agent, true);
  const dest = join(parent, 'forkwing');
  if (lstatSync(dest, { throwIfNoEntry: false })) {
    throw new Error(`Already exists: ${dest}. Back it up outside the skills directory before upgrading.`);
  }

  const [file, content] = (withGate && gates[agent]) || [];
  if (file) {
    console.log(`Adding ${file} to run check.py --gate. This can add a model turn. Remove this file to disable it.`);
    if (agent === 'opencode') console.log('Review the plugin before starting OpenCode. It may run without asking.');
    folder(agent, true, file.split('/').slice(0, -1));
    if (lstatSync(file, { throwIfNoEntry: false })) throw new Error(`Already exists: ${file}. Install without --gate to keep it.`);
  }
  const staging = mkdtempSync(join(parent, '..', '.forkwing-'));
  try {
    const guide = readFileSync(join(skill, 'SKILL.md'), 'utf8');
    const head = guide.indexOf('\n---\n') + 1;
    writeFileSync(join(staging, 'SKILL.md'), agent === 'claude-code' ? guide.slice(0, head) + gate + guide.slice(head) : guide);
    copy(join(skill, 'references'), join(staging, 'references'), /\.md$/, file && agent);
    mkdirSync(join(staging, 'scripts'));
    for (const script of scripts) copy(join(skill, 'scripts', script), join(staging, 'scripts', script), /\.py$/);
    for (const name of ['NOTICE', 'LICENSE']) {
      const notice = join(root, name);
      if (lstatSync(notice, { throwIfNoEntry: false })?.isFile()) cpSync(notice, join(staging, name));
    }
    if (file) writeFileSync(join(staging, 'gate'), content);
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
  } catch (error) {
    rmSync(staging, { recursive: true, force: true });
    throw error;
  }
  console.log(`Installed Forkwing v${version} for ${agent} in ${dest}`);
  if (file && agent === 'codex') console.log('Experimental. Review this project and the Stop hook in /hooks. It is bound to this directory.');
  if (file && agent !== 'codex') console.log('Review the project code before trusting it.');
  if (agent === 'codex') console.log('In Codex, start your request with $forkwing. It shows the model only the names of skills.');
  if (agent === 'claude-code') {
    console.log('The Stop hook in SKILL.md runs check.py --gate. Review it before trusting it.');
    console.log('With many other skills installed, type /forkwing once. Until then Claude Code may hide what it is for.');
  }
}

function main(args) {
  if (args.length === 1 && ['--version', '-v'].includes(args[0])) return console.log(`v${version}`);
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) return console.log(help);
  const action = args[0] === 'add-helpers' ? addHelpers : install;
  if (['install', 'add-helpers'].includes(args[0])) args.shift();
  const withGate = action === install && args.includes('--gate');
  if (withGate) args.splice(args.indexOf('--gate'), 1);
  if (!args.length) return action('codex', withGate);
  if (args.length === 2 && args[0] === '--agent') return action(args[1], withGate);
  throw new Error(help);
}

try {
  main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

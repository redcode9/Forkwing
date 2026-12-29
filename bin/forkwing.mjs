#!/usr/bin/env node
import { chmodSync, cpSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const { version } = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const targets = new Map([
  ['codex', '.agents'],
  ['claude-code', '.claude'],
  ['opencode', '.opencode'],
]);
const help = `Forkwing v${version}
Usage: forkwing [install] [--agent codex|claude-code|opencode]
       forkwing add-helpers [--agent codex|claude-code|opencode]
       forkwing add-local
       forkwing --version

Run in the target project. The default agent is Codex.
Installs the instructions, check.py and look.py. add-helpers adds the optional Python tools.
add-local adds one plugin to OpenCode that helps small models on your own computer. It does nothing for cloud models.
Existing files are never overwritten.`;
const skill = join(root, 'skills', 'forkwing');
const helpers = ['profiles', 'schemas', 'scripts'];
const scripts = ['check.py', 'look.py']; // the scripts of the default installation
// Claude Code reads hooks from the head of a skill. This one keeps the agent at work until all changes were tested together.
const gate = `hooks:
  Stop:
    - hooks:
        - type: command
          command: f="$CLAUDE_PROJECT_DIR/.claude/skills/forkwing/scripts/check.py"; [ ! -f "$f" ] || python3 "$f" --gate
          timeout: 30
`;

function copy(from, to, types) {
  cpSync(from, to, {
    recursive: true,
    filter(source) {
      const entry = lstatSync(source);
      if (entry.isSymbolicLink()) throw new Error('Unexpected link in the skill.');
      return entry.isDirectory() ? !source.endsWith('__pycache__') : types.test(source);
    },
  });
}

function folder(agent, create) {
  if (!targets.has(agent)) throw new Error('Unsupported agent. Run forkwing --help.');
  let parent = process.cwd();
  for (const component of [targets.get(agent), 'skills']) {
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
function install(agent) {
  const parent = folder(agent, true);
  const dest = join(parent, 'forkwing');
  if (lstatSync(dest, { throwIfNoEntry: false })) {
    throw new Error(`Already exists: ${dest}. Back it up outside the skills directory before upgrading.`);
  }

  const staging = mkdtempSync(join(parent, '..', '.forkwing-'));
  try {
    const guide = readFileSync(join(skill, 'SKILL.md'), 'utf8');
    const head = guide.indexOf('\n---\n') + 1;
    writeFileSync(join(staging, 'SKILL.md'), agent === 'claude-code' ? guide.slice(0, head) + gate + guide.slice(head) : guide);
    copy(join(skill, 'references'), join(staging, 'references'), /\.md$/);
    mkdirSync(join(staging, 'scripts'));
    for (const script of scripts) copy(join(skill, 'scripts', script), join(staging, 'scripts', script), /\.py$/);
    for (const name of ['NOTICE', 'LICENSE']) {
      const file = join(root, name);
      if (lstatSync(file, { throwIfNoEntry: false })?.isFile()) cpSync(file, join(staging, name));
    }
    renameSync(staging, dest);
  } catch (error) {
    rmSync(staging, { recursive: true, force: true });
    throw error;
  }
  console.log(`Installed Forkwing v${version} for ${agent} in ${dest}`);
  if (agent === 'codex') console.log('In Codex, start your request with $forkwing. It shows the model only the names of skills.');
  if (agent === 'opencode') console.log('Does your model run on your own computer? Then also run: npx forkwing@latest add-local');
  if (agent === 'claude-code') {
    console.log('With many other skills installed, type /forkwing once. Until then Claude Code may hide what it is for.');
  }
}

function addLocal() {
  let parent = process.cwd();
  for (const component of ['.opencode', 'plugins']) {
    parent = join(parent, component);
    const entry = lstatSync(parent, { throwIfNoEntry: false });
    if (!entry) mkdirSync(parent);
    else if (!entry.isDirectory()) throw new Error(`Expected a real directory at ${parent}`);
  }
  const file = join(parent, 'forkwing.js');
  if (lstatSync(file, { throwIfNoEntry: false })) throw new Error(`Already exists: ${file}. Delete it first to get the version of v${version}.`);
  writeFileSync(file, readFileSync(join(skill, 'local', 'opencode.js')), { flag: 'wx' });
  console.log(`Added ${file}. Restart OpenCode. Delete the file to remove it.`);
}

function main(args) {
  if (args.length === 1 && ['--version', '-v'].includes(args[0])) return console.log(`v${version}`);
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) return console.log(help);
  if (args.length === 1 && args[0] === 'add-local') return addLocal();
  const action = args[0] === 'add-helpers' ? addHelpers : install;
  if (['install', 'add-helpers'].includes(args[0])) args.shift();
  if (!args.length) return action('codex');
  if (args.length === 2 && args[0] === '--agent') return action(args[1]);
  throw new Error(help);
}

try {
  main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

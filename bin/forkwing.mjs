#!/usr/bin/env node
import { cpSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync } from 'node:fs';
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
       forkwing --version

Run in the target project. The default agent is Codex.
Existing installations are never overwritten.`;

function install(agent) {
  if (!targets.has(agent)) throw new Error('Unsupported agent. Run forkwing --help.');
  let parent = process.cwd();
  for (const component of [targets.get(agent), 'skills']) {
    parent = join(parent, component);
    const entry = lstatSync(parent, { throwIfNoEntry: false });
    if (!entry) mkdirSync(parent);
    else if (!entry.isDirectory()) throw new Error(`Expected a real directory at ${parent}`);
  }
  const dest = join(parent, 'forkwing');
  if (lstatSync(dest, { throwIfNoEntry: false })) {
    throw new Error(`Already exists: ${dest}. Back it up outside the skills directory before upgrading.`);
  }

  const staging = mkdtempSync(join(parent, '.forkwing-'));
  try {
    cpSync(join(root, 'skills', 'forkwing'), staging, {
      recursive: true,
      filter(source) {
        const entry = lstatSync(source);
        if (entry.isSymbolicLink()) throw new Error('Unexpected link in the skill.');
        return entry.isDirectory() ? !source.endsWith('__pycache__') : /\.(md|json|py)$/.test(source);
      },
    });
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
}

function main(args) {
  if (args.length === 1 && ['--version', '-v'].includes(args[0])) return console.log(`v${version}`);
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) return console.log(help);
  if (args[0] === 'install') args.shift();
  if (!args.length) return install('codex');
  if (args.length === 2 && args[0] === '--agent') return install(args[1]);
  throw new Error(help);
}

try {
  main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

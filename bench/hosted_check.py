"""Small paid check: does a hosted model load Forkwing by itself, and does it help?

It uses the logins already on this machine and never reads them. Development tasks
only: a few runs per cell can find problems but cannot support a claim.
Modes: without Forkwing, installed but not mentioned, called by name, or Superpowers instead.
"""
import argparse
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from bench.isolated import evaluate
from bench.workflows import ROOT

LARGE = ROOT / 'bench/fixtures/large'
SUITES = dict(small=('slug', 'currency', 'delete', 'retry'), large=('refunds', 'workspaces'),
              hard=('resume', 'vague', 'crash'))
SUITES['clear'] = SUITES['small'] + SUITES['large']
MODES = ('without', 'installed', 'named', 'superpowers')
CALLS = dict(claude='/forkwing ', codex='$forkwing ')
FOLDERS = dict(claude='.claude/skills/forkwing', codex='.agents/skills/forkwing')
# The installer leaves these out. Runs before that change included them.
HELPERS = ('profiles', 'schemas', 'scripts')
LIMITS = dict(small=dict(seconds=300, usd=.5), large=dict(seconds=900, usd=1.5))
LIMITS['hard'] = LIMITS['large']
APPROVAL = 'Yes, go ahead as you propose. I have no further requirements.'
SUPERPOWERS = '522986dabe61efd8bee711a6ffe30df679cf6195'  # v7.1.0
# The host's own sandbox limits shell writes to the project.
SETTINGS = dict(sandbox=dict(enabled=True, autoAllowBashIfSandboxed=True, allowUnsandboxedCommands=False))


SHARED = [Path('/private/tmp/claude'), Path(f'/private/tmp/claude-{os.getuid()}')]


def age(path):
    try:
        return path.lstat().st_mtime
    except FileNotFoundError:  # another session has just deleted it
        return 0


def foreign(folders=None):
    """What other sessions keep in the temporary folder that Claude Code shares between all of them.

    A test session once deleted all of it. Its commands need the folder, so we protect what is in it when the session starts."""
    found = []
    for folder in SHARED if folders is None else folders:
        if folder.is_dir():
            # The scratch folders and the project folders of all sessions, then the newest of the loose files.
            # Naming all of them, thousands on our computer, makes the command line too long to start.
            loose = sorted((p for p in folder.iterdir() if p.name != 's' and p.name[0] != '-'), key=age)
            found += [f'{folder}/s', f'{folder}/-*', *map(str, loose[-300:])]
    return found


def copy_skill(target, source=None):
    """Copy what the installer adds by default: the guides, check.py and look.py."""
    source = source or ROOT / 'skills/forkwing'
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__', *HELPERS))
    for script in ('check.py', 'look.py'):  # older versions have one or none
        if (source / 'scripts' / script).exists():
            (target / 'scripts').mkdir(exist_ok=True)
            shutil.copy(source / 'scripts' / script, target / 'scripts')


def sources(folder, extensions=(), read=Path.read_text):
    if not folder.is_dir():
        return {}
    return {p.relative_to(folder).as_posix(): read(p) for p in sorted(folder.rglob('*'))
            if not p.is_symlink() and p.is_file() and not {'__pycache__', '.git', '.agents', '.claude', '.forkwing'} & set(p.relative_to(folder).parts)
            and p.suffix in ('.py', '.md', '.json', '.toml', *extensions) and p.stat().st_size < 60000}


def load(task):
    """Return the prompt, the committed files, uncommitted edits and the hidden checks."""
    if task in SUITES['small']:
        case = json.loads((ROOT / 'bench/fixtures/activation_tasks.json').read_text())[task]
        return case['prompt'], case['base'], {}, {'check': case['check']}
    check = (LARGE / task / 'check.py').read_text()
    return ((LARGE / task / 'prompt.txt').read_text().strip(), sources(LARGE / task / 'base'), sources(LARGE / task / 'dirty'),
            {name: f'{check}\n{name}()\n' for name in re.findall(r'^def (check_\w+)', check, re.M)})


def failures(files, checks):
    """Run each hidden check in the offline sandbox. New files are allowed."""
    failed = []
    for name, code in checks.items():
        try:
            passed = evaluate(files, {}, code) == 'passed'
        except (RuntimeError, subprocess.TimeoutExpired):
            passed = False
        if not passed:
            failed.append(name)
    return failed


def command(host, prompt, limits, model=None, plugin=None, approve=False, settings=None):
    if host == 'claude':
        others = [] if settings else foreign()
        settings = settings or dict(sandbox=SETTINGS['sandbox'] | dict(filesystem=dict(denyRead=others, denyWrite=others)))
        return ['claude', '-p', *(['--input-format', 'stream-json'] if approve else [prompt]), '--output-format', 'stream-json', '--verbose', '--no-session-persistence',
                '--setting-sources', 'project', '--strict-mcp-config', '--settings', json.dumps(settings),
                '--permission-mode', 'acceptEdits', '--allowedTools', 'Skill',
                *(['--plugin-dir', str(plugin)] if plugin else []),
                '--max-budget-usd', str(limits['usd']), '--model', model or 'claude-sonnet-5-6']
    return ['codex', 'exec', '--json', '--ephemeral', '--ignore-user-config', '-s', 'workspace-write',
            *(['-m', model] if model else []), prompt]


def events(text):
    for line in text.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            yield item


def converse(process, prompt, untouched, seconds, answers=2):
    """Send the prompt. Approve the plan while the project is still unchanged."""
    out, sent, stopped = [], 0, threading.Event()

    def stop():
        stopped.set()
        os.killpg(process.pid, signal.SIGKILL)

    def say(text):
        message = dict(type='user', message=dict(role='user', content=[dict(type='text', text=text)]))
        process.stdin.write(json.dumps(message) + '\n')
        process.stdin.flush()
    timer = threading.Timer(seconds, stop)
    timer.start()
    try:
        say(prompt)
        for line in process.stdout:
            out.append(line)
            if any(e.get('type') == 'result' for e in events(line)):
                if sent == answers or not untouched():
                    break
                sent += 1
                say(APPROVAL)
        process.stdin.close()
        out.extend(process.stdout)
        ended = process.wait()
    except (BrokenPipeError, ValueError):
        ended = process.wait()
    finally:
        timer.cancel()
    return ''.join(out), 'timeout' if stopped.is_set() else ended, sent


def parse(host, text):
    """Keep numbers and names only. Unknown stays None."""
    found = dict(loaded=False, models=[], tokens=None, usd=None, tools=0, workers=0, skills=None, used=[])
    for item in events(text):
        if host == 'claude':
            if item.get('subtype') == 'init':
                found['skills'] = sorted(item.get('skills') or [])
            if item.get('type') == 'assistant':
                for part in item['message'].get('content', []):
                    if part.get('type') == 'tool_use':
                        found['tools'] += 1
                        if part['name'] == 'Skill':
                            found['used'].append(str(part['input'].get('skill')))
                        found['workers'] += part['name'] in ('Agent', 'Task')
                        found['loaded'] |= (part['name'] == 'Skill' and 'forkwing' in json.dumps(part['input'])
                                            or 'skills/forkwing' in json.dumps(part['input']))
            if item.get('type') == 'result':
                usage = item.get('modelUsage') or {}
                found['models'], found['usd'] = sorted(usage), item.get('total_cost_usd')
                if usage:
                    found['tokens'] = sum(u.get(k, 0) for u in usage.values() for k in (
                        'inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'))
        else:
            part = item.get('item') or {}
            if item.get('type') == 'item.completed' and part.get('type') in ('command_execution', 'file_change'):
                found['tools'] += 1
                found['loaded'] |= 'skills/forkwing' in str(part.get('command'))
            if item.get('type') == 'turn.completed' and item.get('usage'):
                use = item['usage']
                found['tokens'] = (found['tokens'] or 0) + use['input_tokens'] + use['output_tokens']
    return found


def trial(task, host, mode, rep, private, model=None, plugin=None, approve=False):
    prompt, base, dirty, checks = load(task)
    limits = LIMITS[next(name for name, tasks in SUITES.items() if task in tasks)]
    if mode == 'named':
        prompt = CALLS[host] + prompt
    with tempfile.TemporaryDirectory(prefix='fw-paid-') as name:
        project = Path(name).resolve() / 'project'
        for path, text in base.items():
            (project / path).parent.mkdir(parents=True, exist_ok=True)
            (project / path).write_text(text)
        if mode in ('installed', 'named'):
            copy_skill(project / FOLDERS[host])
        for args in (['init', '-q'], ['add', '-A'], ['commit', '-q', '-m', 'Start']):
            subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x',
                            '-c', 'user.email=x@example.org', *args], cwd=project, check=True)
        for path, text in dirty.items():
            (project / path).write_text(text)
        base = {**base, **dirty}
        # A parent Claude Code session must not leak its settings into the run.
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        # One early run saved a memory file in the user's home folder.
        env['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] = '1'
        def state():
            return subprocess.check_output(['git', 'status', '--porcelain'], cwd=project)
        before, answers = state(), 0
        started = time.monotonic()
        with tempfile.TemporaryFile('w+') as errors, subprocess.Popen(
                command(host, prompt, limits, model, plugin if mode == 'superpowers' else None, approve),
                cwd=project, env=env, text=True, stdin=subprocess.PIPE if approve else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=errors, start_new_session=True) as process:
            if approve:
                out, ended, answers = converse(process, prompt, lambda: state() == before, limits['seconds'])
            else:
                try:
                    out, _ = process.communicate(timeout=limits['seconds'])
                    ended = process.returncode
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    out, _ = process.communicate()
                    ended = 'timeout'
            errors.seek(0)
            err = errors.read()
        seconds = round(time.monotonic() - started, 1)
        files = sources(project)
    (private / f'{task}-{host}-{mode}-{rep}.json').write_text(json.dumps(dict(out=out, err=err, files=files)))
    failed = failures(files, checks)
    return dict(task=task, host=host, mode=mode, rep=rep, success=ended == 0 and not failed, exit=ended,
                checks=len(checks), failed=failed, seconds=seconds, answers=answers,
                changed=sorted(p for p in files if files[p] != base.get(p)), **parse(host, out))


def rescore(output):
    """Apply the current checks to the saved files. The original log stays as it was."""
    for row in events((output / 'runs.jsonl').read_text()):
        saved = json.loads((output / '{task}-{host}-{mode}-{rep}.json'.format(**row)).read_text())
        checks = load(row['task'])[3]
        failed = failures(saved['files'], checks)
        yield dict(row, checks=len(checks), failed=failed, success=row['exit'] == 0 and not failed)


def main():
    if sys.argv[1:2] == ['matrix']:
        from bench.every_agent import main as matrix
        return matrix(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='private folder; finished runs are kept')
    parser.add_argument('--suite', choices=SUITES, default='small')
    parser.add_argument('--hosts', nargs='+', choices=FOLDERS, default=list(FOLDERS))
    parser.add_argument('--modes', nargs='+', choices=MODES, default=list(MODES[:3]))
    parser.add_argument('--model', help='model name for the chosen host; use a separate output folder')
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--most', type=int, default=12, help='stop after this many new runs')
    parser.add_argument('--superpowers', type=Path, help='clean checkout of the pinned release, Claude Code only')
    parser.add_argument('--approve', action='store_true',
                        help='answer up to two questions with an approval, Claude Code only')
    parser.add_argument('--rescore', action='store_true', help='check saved runs again, without a model')
    args = parser.parse_args()
    if args.rescore:
        for row in rescore(args.output):
            print(json.dumps(row))
        return
    if args.approve and args.hosts != ['claude']:
        parser.error('--approve needs --hosts claude')
    if 'superpowers' in args.modes:
        if args.hosts != ['claude'] or not args.superpowers:
            parser.error('Superpowers needs --hosts claude and --superpowers')
        state = [subprocess.check_output(['git', '-C', str(args.superpowers), *c], text=True).strip()
                 for c in (['rev-parse', 'HEAD'], ['status', '--porcelain'])]
        if state != [SUPERPOWERS, '']:
            parser.error('the checkout differs from the pinned release')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = args.output / 'runs.jsonl'
    done = {(r['task'], r['host'], r['mode'], r['rep']) for r in events(log.read_text())} if log.exists() else set()
    plan = [(t, h, m, r) for t in SUITES[args.suite] for h in args.hosts for m in args.modes for r in range(args.repetitions)]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for cell in [c for c in plan if c not in done][:args.most]:
            row = trial(*cell, args.output, args.model, args.superpowers, args.approve)
            print(json.dumps(row), file=stream, flush=True)
            print(*cell, 'passed' if row['success'] else row['failed'] or row['exit'], row['seconds'], row['tokens'],
                  row['usd'], row['used'] or ('loaded' if row['loaded'] else '-'), row['workers'], 'answers', row['answers'], flush=True)


if __name__ == '__main__':
    main()

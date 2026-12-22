"""Small paid check: does a hosted model load Forkwing by itself, and does it help?

It uses the logins already on this machine and never reads them. Development tasks
only, one run per cell: it can find problems but cannot support a claim.
"""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import tempfile
import time

from bench.local_pilot import candidate, score
from bench.workflows import ROOT

TASKS = json.loads((ROOT / 'bench/fixtures/activation_tasks.json').read_text())
CHOSEN = ('slug', 'currency', 'delete', 'retry')
FOLDERS = dict(claude='.claude/skills/forkwing', codex='.agents/skills/forkwing')
LIMITS = dict(seconds=300, usd=.5)
# The host's own sandbox limits shell writes to the project.
SETTINGS = dict(sandbox=dict(enabled=True, autoAllowBashIfSandboxed=True, allowUnsandboxedCommands=False))


def command(host, prompt, model=None):
    if host == 'claude':
        return ['claude', '-p', prompt, '--output-format', 'stream-json', '--verbose', '--no-session-persistence',
                '--setting-sources', 'project', '--strict-mcp-config', '--settings', json.dumps(SETTINGS),
                '--permission-mode', 'acceptEdits', '--allowedTools', 'Skill',
                '--max-budget-usd', str(LIMITS['usd']), '--model', model or 'claude-sonnet-5-6']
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


def parse(host, text):
    """Keep numbers and names only. Unknown stays None."""
    found = dict(loaded=False, models=[], tokens=None, usd=None, tools=0, skills=None)
    for item in events(text):
        if host == 'claude':
            if item.get('subtype') == 'init':
                found['skills'] = sorted(item.get('skills') or [])
            if item.get('type') == 'assistant':
                for part in item['message'].get('content', []):
                    if part.get('type') == 'tool_use':
                        found['tools'] += 1
                        found['loaded'] |= part['name'] == 'Skill' and 'forkwing' in json.dumps(part['input'])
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
                found['loaded'] |= 'skills/forkwing/SKILL.md' in str(part.get('command'))
            if item.get('type') == 'turn.completed' and item.get('usage'):
                use = item['usage']
                found['tokens'] = (found['tokens'] or 0) + use['input_tokens'] + use['output_tokens']
    return found


def trial(task, host, forkwing, private, model=None):
    case = TASKS[task]
    with tempfile.TemporaryDirectory(prefix='fw-paid-') as name:
        project = Path(name).resolve() / 'project'
        project.mkdir()
        for path, text in case['base'].items():
            (project / path).write_text(text)
        if forkwing:
            shutil.copytree(ROOT / 'skills/forkwing', project / FOLDERS[host],
                            ignore=shutil.ignore_patterns('__pycache__'))
        subprocess.run(['git', 'init', '-q'], cwd=project, check=True)
        subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=x', '-c', 'user.email=x@example.org',
                        'commit', '-q', '--allow-empty', '-m', 'Start'], cwd=project, check=True)
        # A parent Claude Code session must not leak its settings into the run.
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        # One early run saved a memory file in the user's home folder.
        env['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] = '1'
        started = time.monotonic()
        with subprocess.Popen(command(host, case['prompt'], model), cwd=project, env=env, text=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              start_new_session=True) as process:
            try:
                out, err = process.communicate(timeout=LIMITS['seconds'])
                ended = process.returncode
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                out, err = process.communicate()
                ended = 'timeout'
        seconds = round(time.monotonic() - started, 1)
        result = candidate(case['base'])(project)
        (private / f'{task}-{host}-{"with" if forkwing else "without"}.json').write_text(
            json.dumps(dict(out=out, err=err, files=result['files'])))
        outcome = 'timeout' if ended == 'timeout' else score(case['base'], result['files'], case['check'])
        return dict(task=task, host=host, forkwing=forkwing, outcome=outcome, exit=ended, seconds=seconds,
                    **parse(host, out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='private folder; finished runs are kept')
    parser.add_argument('--most', type=int, default=16, help='stop after this many new runs')
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = args.output / 'runs.jsonl'
    done = {(r['task'], r['host'], r['forkwing']) for r in events(log.read_text())} if log.exists() else set()
    plan = [(t, h, f) for t in CHOSEN for h in FOLDERS for f in (False, True)]
    random.Random(2212).shuffle(plan)
    with log.open('a') as stream:
        for cell in [c for c in plan if c not in done][:args.most]:
            row = trial(*cell, args.output)
            print(json.dumps(row), file=stream, flush=True)
            print(json.dumps(dict(row, skills=len(row['skills'] or []))), flush=True)


if __name__ == '__main__':
    main()

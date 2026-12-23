"""One cheap paid call: does the host load a compared workflow? No workflow is started."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

from bench import arms
from bench.hosted_check import command, events

MODEL = 'claude-haiku-5-5'
USD = .05


def check_command(plugin):
    return [*command('claude', 'Reply with OK. Do not use any tool.', dict(usd=USD), MODEL, plugin),
            '--include-hook-events', '--disallowedTools', 'WebFetch', 'WebSearch']


def summary(name, text):
    arm, found = arms.ARMS[name], list(events(text))
    init = next((e for e in found if e.get('subtype') == 'init'), {})
    own = arm['plugin'] + ':'
    plugins = [p.get('name') for p in init.get('plugins') or []]
    skills = [s for s in init.get('skills') or [] if s.startswith(own)]
    wanted = arm['prefix'].strip().lstrip('/')
    ready = not wanted or wanted in (init.get('slash_commands') or [])
    hooks = [e for e in found if e.get('subtype') == 'hook_response']
    result = next((e for e in found if e.get('type') == 'result'), {})
    return dict(arm=name, active=arm['plugin'] in plugins and bool(skills) and ready, skills=len(skills),
                agents=sum(a.startswith(own) for a in init.get('agents') or []), command=wanted or None,
                command_found=ready, mcp=[s.get('name') for s in init.get('mcp_servers') or []],
                hooks=len(hooks), failed_hooks=[e.get('hook_name') for e in hooks if e.get('exit_code')],
                usd=result.get('total_cost_usd'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arms', type=Path, required=True, help='folder with one checkout per arm')
    parser.add_argument('--arm', nargs='+', choices=arms.ARMS, default=list(arms.ARMS))
    parser.add_argument('--print-only', action='store_true', help='show the calls and start nothing')
    args = parser.parse_args()
    active = True
    for name in args.arm:
        with tempfile.TemporaryDirectory(prefix='fw-arm-') as folder:
            folder = Path(folder).resolve()
            (folder / 'work').mkdir()
            (folder / 'state').mkdir()
            plugin = arms.prepare(name, args.arms / arms.ARMS[name]['folder'], folder / 'plugin')
            call = check_command(plugin)
            if args.print_only:
                print(name, shlex.join(call))
                continue
            subprocess.run(['git', 'init', '-q'], cwd=folder / 'work', check=True)
            env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
            env['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] = '1'
            done = subprocess.run(call, cwd=folder / 'work', env=arms.environment(name, folder / 'state', env),
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
            found = summary(name, done.stdout)
            active &= found['active']
            print(json.dumps(found), flush=True)
    raise SystemExit(not active)


if __name__ == '__main__':
    main()

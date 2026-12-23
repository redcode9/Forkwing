"""Check offline whether Hermes finds and loads an installed Forkwing. No model is used.

A loopback server plays the model and records what Hermes sends. Usage:
python3.11 -m bench.hermes_activation HERMES_PYTHON HERMES_SOURCE
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from bench.activation_sandbox import run_host, sandbox
from bench.pi_activation import model, observe
from bench.workflows import ROOT

# The agent class of Hermes in one process, as its Python library guide shows. The command starts a background service.
SESSION = """
import sys
from agent.skill_commands import build_skill_invocation_message, scan_skill_commands
from run_agent import AIAgent
prompt = 'Say hello'
if sys.argv[2]:
    scan_skill_commands()
    prompt = build_skill_invocation_message('/forkwing', prompt) or prompt
AIAgent(base_url=sys.argv[1], api_key='none', provider='custom', model='fixture', max_iterations=3,
        quiet_mode=True).chat(prompt)
"""
CASES = {
    'named': (True, True, True),
    'read by the model': (False, True, True),
    'project not trusted': (False, False, True),
    'not installed': (False, True, False),
}


def tools(request):
    return [t.get('function', t).get('name') for t in request.get('tools', [])]


def case(python, source, named, trusted, installed, read):
    requests = []
    with tempfile.TemporaryDirectory(prefix='fw-hermes-') as name:
        home = Path(name).resolve()
        project, config = home / 'project', home / '.hermes'
        project.mkdir()
        config.mkdir()
        env = dict(HOME=str(home), HERMES_HOME=str(config), TMPDIR=str(home), PATH='/usr/bin:/bin', TERM='dumb',
                   LANG='en_US.UTF-8', PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE='1', GIT_CONFIG_NOSYSTEM='1')
        subprocess.run(['git', 'init', '-q'], cwd=project, env=env, check=True)
        if installed:
            subprocess.run(['node', str(ROOT / 'bin/forkwing.mjs')], cwd=project, check=True, stdout=subprocess.DEVNULL)
        with model(requests, ('skill_view', dict(name='forkwing')) if read else None) as port:
            box = sandbox(home, port, project, env)
            try:
                if trusted:
                    run_host(box, project, env, [str(python), '-m', 'hermes_cli.main', 'skills', 'trust'], 60)
                code = run_host(box, project, env, [
                    str(python), '-c', SESSION, f'http://localhost:{port}/v1', 'named' if named else ''], 120)
            except subprocess.TimeoutExpired:
                code = 'timeout'
        result = dict(exit=code, requests=len(requests))
        if requests:
            result |= observe(requests) | dict(can_delegate='delegate_task' in tools(requests[0]))
        return result


def main():
    python, source = Path(sys.argv[1]).absolute(), Path(sys.argv[2]).resolve()  # a venv python is a link
    for name, (named, trusted, installed) in CASES.items():
        print(json.dumps(dict(case=name, **case(python, source, named, trusted, installed, name == 'read by the model'))))


if __name__ == '__main__':
    main()

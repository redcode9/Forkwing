"""Check offline how Hermes runs workers for Forkwing. No model is used.

A loopback server plays the lead and the workers. Each worker waits until the others have started, changes its own
file and leaves its test command with check.py. Then the lead repeats all commands. Usage:
python3.11 -m bench.hermes_workers HERMES_PYTHON HERMES_SOURCE
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from bench.activation_sandbox import MAX_REQUEST, parse_request, run_host, sandbox
from bench.hermes_activation import tools
from bench.pi_activation import answer
from bench.workflows import ROOT

# In a chat the results come back as a new message after the turn. The command does this; here the script does.
SESSION = '''
import sys
from agent.skill_commands import build_skill_invocation_message, scan_skill_commands
from run_agent import AIAgent
from tools.process_registry import process_registry
from agent.completion_notices.rendering import format_process_notification
scan_skill_commands()
prompt = build_skill_invocation_message('/forkwing', 'Do the tickets')
agent = AIAgent(base_url=sys.argv[1], api_key='none', provider='custom', model='fixture', max_iterations=6, quiet_mode=True)
done = agent.run_conversation(prompt)
if sys.argv[2] == 'chat':
    event = process_registry.completion_queue.get(timeout=90)
    agent.run_conversation(format_process_notification(event), conversation_history=done['messages'])
'''
CASES = [('one-shot', 2), ('one-shot', 3), ('chat', 2), ('chat', 3)]
SKILL = '.agents/skills/forkwing'
CHECK = f'python3 {SKILL}/scripts/check.py'
TEST = '''import unittest
from {0} import value


class Value(unittest.TestCase):
    def test_{0}(self): self.assertEqual(value(), 2)
'''


def actor(request):
    """Workers get their task in the first user message, the lead does not."""
    first = json.dumps(next((m['content'] for m in request['messages'] if m['role'] == 'user'), ''))
    return next((name for name in 'abc' if f'WORKER-{name}' in first), 'lead')


def worker(name, names):
    others = ' && '.join(f'[ -f ../{n}.started ]' for n in names)
    return (f'touch ../{name}.started; for i in 1 2 3 4 5 6 7 8 9 10; do {others} && touch ../{name}.met && break; sleep 1; done; '
            f'printf "def value():\\n    return 2\\n" > {name}.py; {CHECK} --task {name} "python3 -m unittest test_{name}"')


def calls(project, names):
    rules = project / SKILL / 'references/worker.md'
    tasks = [dict(goal=f'WORKER-{n}: make value() in {n}.py return 2. Change only {n}.py.',
                  context=f'First read {rules} and follow it.') for n in names]
    allow = ' '.join(f'--allow {n}.py' for n in names)
    return dict(lead=[('delegate_task', dict(tasks=tasks)), ('terminal', dict(command=f'{CHECK} --all {allow}'))],
                **{n: [('terminal', dict(command=worker(n, names)))] for n in names})


def results(request):
    return [m['content'] if isinstance(m['content'], str) else json.dumps(m['content'])
            for m in request['messages'] if m['role'] == 'tool']


def case(python, source, mode, names):
    seen, lock = {n: [] for n in ('lead', *names)}, threading.Lock()
    with tempfile.TemporaryDirectory(prefix='fw-hermes-') as folder:
        home = Path(folder).resolve()
        project, config = home / 'project', home / '.hermes'
        project.mkdir()
        config.mkdir()
        script = calls(project, names)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                request = parse_request(self.rfile.read(length), length) if length <= MAX_REQUEST else {}
                if 'messages' not in request:
                    return self.send_error(404)
                with lock:
                    who = actor(request)
                    seen[who].append(request)
                    turn = len(results(request))
                    # In a chat the lead ends its turn and goes on when the results arrive.
                    waiting = mode == 'chat' and who == 'lead' and turn == 1 and request['messages'][-1]['role'] == 'tool'
                body = answer(script[who][turn] if turn < len(script[who]) and tools(request) and not waiting else None)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        env = dict(HOME=str(home), HERMES_HOME=str(config), TMPDIR=str(home), PATH='/usr/bin:/bin', TERM='dumb',
                   LANG='en_US.UTF-8', PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE='1', GIT_CONFIG_NOSYSTEM='1',
                   HERMES_SINGLE_QUERY_SESSION='1' if mode == 'one-shot' else '')
        for name in names:
            (project / f'{name}.py').write_text('def value():\n    return 1\n')
            (project / f'test_{name}.py').write_text(TEST.format(name))
        subprocess.run(['node', str(ROOT / 'bin/forkwing.mjs')], cwd=project, check=True, stdout=subprocess.DEVNULL)
        for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=x', '-c', 'user.email=x@example.org', 'commit', '-qm', 'Start']):
            subprocess.run(['git', *args], cwd=project, env=env, check=True)
        with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            port = server.server_port
            # Hermes opens /dev/null for every command.
            box = sandbox(home, port, project, env) + ' (allow file-write* (literal "/dev/null"))'
            try:
                run_host(box, project, env, [str(python), '-m', 'hermes_cli.main', 'skills', 'trust'], 60)
                code = run_host(box, project, env, [str(python), '-c', SESSION, f'http://localhost:{port}/v1', mode], 180)
            except subprocess.TimeoutExpired:
                code = 'timeout'
            server.shutdown()
        lead = seen['lead'][-1]['messages'] if seen['lead'] else []
        said = json.dumps(lead)
        found = results(dict(messages=lead))
        check = next((r for r in found[1:] if 'exit_code' in r), '')
        return dict(
            exit=code, requests={k: len(v) for k, v in seen.items()},
            side_by_side=all((home / f'{n}.met').exists() for n in names),
            in_the_lead_checkout=all('return 2' in (project / f'{n}.py').read_text() for n in names),
            workers_can_delegate=any('delegate_task' in tools(seen[n][0]) for n in names if seen[n]),
            told_to_wait='END YOUR TURN' in said, reported=max((json.dumps(m).count('Done.') for m in lead if m['role'] != 'assistant'), default=0),
            first_result=found[0][:700].replace(str(home), '~') if found else None,
            lead_check=check[:900].replace(str(home), '~'))


def main():
    python, source = Path(sys.argv[1]).absolute(), Path(sys.argv[2]).resolve()
    for mode, count in CASES:
        print(json.dumps(dict(case=f'{mode}, {count} workers', **case(python, source, mode, 'abc'[:count])), indent=1), flush=True)


if __name__ == '__main__':
    main()

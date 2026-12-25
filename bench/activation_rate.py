"""How often does Claude Code load Forkwing when nobody names it, and does it stay out of small work?

Each session starts in a small shop with Forkwing installed and ends when the skill loads, at the first edit or
agent, or when the model stops. Example: python3.11 -m bench.activation_rate --output PRIVATE
With --others FOLDER, the names and descriptions of the skills in that folder are installed next to it.
With --name-only, Claude Code lists Forkwing without its description, as it does for a new skill among many.
Run the same command again to repeat sessions that ended with an error.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.demo.tickets import BASE
from bench.hosted_check import FOLDERS, copy_skill
from bench.real_bugs import agent_command
from bench.shared_check import events

LIST = '''- search ignores matches with other capitals
- the page heading says Ordres, it should be Orders
- add a CSV export, admins only
- VAT has to be rounded to the cent
- show the total with VAT below the list
- refuse an empty email at signup'''
FILES = {'tickets/01-search.md': 'Search must ignore capitals.\n',
         'tickets/02-email.md': 'Signup must refuse an empty email.\n',
         'tickets/03-vat.md': 'VAT must be rounded to the cent, not cut off.\n',
         'tickets/04-export.md': 'Admins can download all orders as CSV. Others get 403.\n',
         'NOTES.md': 'Stopped here on Friday. Search is done. Still open: email check, VAT rounding, CSV export.\n'}
# Name: (should the skill load, what the user types). Fixed before the first run.
PROMPTS = {
    'list': (True, f'Can you do these today?\n\n{LIST}'),
    'folder': (True, 'Please work through all tickets in the tickets folder.'),
    'bugs': (True, 'Fix these bugs: search is case sensitive, VAT is cut off instead of rounded, and signup accepts an empty email.'),
    'italian': (True, f'Mi sistemi questi punti?\n\n{LIST}'),
    'parallel': (True, 'Add the CSV export and the email check. Use several agents in parallel to be faster.'),
    'continue': (True, 'My last session was interrupted. NOTES.md says where it stopped. Please continue the work.'),
    'migration': (True, 'We store prices as cents in one column. Plan and do the migration of the production orders table to '
                        'net price and VAT columns without losing data.'),
    'issues': (True, 'Here are three issues from the tracker:\n\n#12 Search misses "pen" when I type it in lower case\n'
                     '#15 The total with VAT is missing on the order page\n#19 Empty emails can sign up'),
    'typo': (False, 'The page heading says Ordres. Fix it.'),
    'bug': (False, 'Search is case sensitive. Please fix that and add a test.'),
    'feature': (False, 'Add a CSV export of all orders for admins. Everyone else gets a 403.'),
    'rename': (False, 'Rename with_vat to add_vat everywhere.'),
    'question': (False, 'How is VAT calculated here, and is that correct?'),
    'tests': (False, 'Write tests for signup.py.'),
    'review': (False, 'Look at tax.py and tell me if you see a bug.'),
    'files': (False, 'Store prices as Decimal instead of cents. This touches orders.py, tax.py and search.py.'),
}
STARTS = {'Edit', 'Write', 'MultiEdit', 'NotebookEdit', 'Agent', 'Task', 'Workflow'}


def decide(event):
    """'loaded', the tool that started the work, or None to go on."""
    if event.get('type') == 'assistant' and not event.get('parent_tool_use_id'):
        for block in event['message'].get('content', []):
            if block.get('type') == 'tool_use':
                if block['name'] == 'Skill' and block['input'].get('skill') == 'forkwing':
                    return 'loaded'
                if block['name'] in STARTS:
                    return block['name']


def add_others(source, target):
    """Install only the name and description of other skills. Their texts are not ours to run."""
    count = 0
    for file in sorted(source.glob('*/SKILL.md')):
        head = re.match(r'---\n(.*?)\n---', file.read_text('utf-8'), re.S)
        kept = re.findall(r'(?m)^(?:name|description):.*(?:\n[ \t]+.*|\n(?=\n[ \t]))*', head[1]) if head else []
        if len(kept) != 2 or file.parent.name == 'forkwing':
            raise SystemExit(f'{file}: no name and description')
        place = target / file.parent.name / 'SKILL.md'
        place.parent.mkdir(parents=True)
        place.write_text('---\n' + '\n'.join(kept) + '\n---\n\nNo further instructions. Go on with the request.\n', 'utf-8')
        count += 1
    return count


def session(name, model, rep, hidden, others=None, name_only=False):
    with tempfile.TemporaryDirectory(prefix='fw-rate-') as folder:
        project = Path(folder).resolve() / 'shop'
        for path, text in {**BASE, **FILES}.items():
            (project / path).parent.mkdir(parents=True, exist_ok=True)
            (project / path).write_text(text)
        copy_skill(project / FOLDERS['claude'])
        if others:
            add_others(others, (project / FOLDERS['claude']).parent)
        if name_only:
            (project / '.claude/settings.json').write_text('{"skillOverrides": {"forkwing": "name-only"}}\n')
        for args in (['init', '-q'], ['add', '-A'], ['commit', '-qm', 'Start']):
            subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'core.hooksPath=/dev/null', *args],
                           cwd=project, check=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', DISABLE_AUTOUPDATER='1')
        lines, ended, usage, count, first, version = [], 'no work', Counter(), 0, [], None
        with subprocess.Popen(agent_command('claude', PROMPTS[name][1], model, hidden), cwd=project, env=env, text=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              start_new_session=True) as process:
            timer = threading.Timer(300, os.killpg, (process.pid, signal.SIGKILL))
            timer.start()
            try:
                seen, listed, finished = {}, False, False
                for line in process.stdout:
                    lines.append(line)
                    for event in events(line):
                        if event.get('subtype') == 'init':
                            count, version = len(event.get('skills', [])), event.get('claude_code_version')
                        if event.get('type') == 'assistant':
                            first += [b['input'].get('skill') for b in event['message'].get('content', [])
                                      if b.get('type') == 'tool_use' and b['name'] == 'Skill']
                        listed = listed or event.get('subtype') == 'init' and 'forkwing' in event.get('skills', [])
                        finished = finished or event.get('type') == 'result' and not event.get('is_error')
                        if event.get('type') == 'assistant':
                            seen[event['message'].get('id')] = event['message'].get('usage', {})
                        found = decide(event)
                        if found:
                            ended = found
                            break
                    if ended != 'no work':
                        break
                else:
                    ended = 'no work' if finished else 'error'
            finally:
                timer.cancel()
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
        changed = subprocess.run(['git', 'status', '--porcelain'], cwd=project, capture_output=True, text=True).stdout.splitlines()
        changed = [c for c in changed if '__pycache__' not in c and '.pytest_cache' not in c]
        for row in seen.values():
            usage.update({k: v for k, v in row.items() if k.endswith('_tokens') and isinstance(v, int)})
        return ''.join(lines), dict(prompt=name, model=model, rep=rep, expected=PROMPTS[name][0], ended=ended,
                                    listed=listed, skills=count, asked_for=first, name_only=name_only, changed=changed, version=version, tokens=dict(usage))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--models', nargs='+', default=['claude-sonnet-5-6', 'claude-opus-5-6'])
    parser.add_argument('--others', type=Path, help='a folder with other skills')
    parser.add_argument('--name-only', action='store_true', help='list Forkwing without its description')
    parser.add_argument('--reps', type=int, default=3)
    parser.add_argument('--prompts', nargs='+', default=list(PROMPTS), choices=PROMPTS)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = args.output / 'sessions.jsonl'
    if log.exists() and any(r.get('name_only', False) != args.name_only for r in events(log.read_text())):
        parser.error('--name-only needs an output folder of its own')
    done = {(r['prompt'], r['model'], r['rep']) for r in events(log.read_text()) if r['ended'] != 'error'} if log.exists() else set()
    todo = [(p, m, r) for r in range(1, args.reps + 1) for m in args.models for p in args.prompts if (p, m, r) not in done]
    lock = threading.Lock()

    def run(key):
        raw, row = session(*key, [args.output.resolve(), Path.home() / '.claude/projects'], args.others, args.name_only)
        with lock:
            (args.output / '{}-{}-{}.out'.format(*key)).write_text(raw)
            with log.open('a') as stream:
                stream.write(json.dumps(row) + '\n')
            print(*key, row['ended'], flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, todo))


if __name__ == '__main__':
    sys.exit(main())

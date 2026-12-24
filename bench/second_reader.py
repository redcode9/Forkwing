"""Ask a fresh reader whether a delivered change does what its ticket says.

The changes come from saved ticket sessions whose hidden tests already ran. The reader gets the ticket and the
change, not the verdict. Example:
python3.11 -m bench.second_reader --saved SAVED --grades GRADES... --tasks TASKS... --clones CLONES --output PRIVATE
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bench import quality
from bench.real_bugs import agent_command, export
from bench.shared_check import events

RIGHT = 14  # solved tickets to compare with
REQUEST = '''You did not write this change. TASK.md holds the task and CHANGE.diff the change, which is already applied in this
project. Compare every sentence of the task with the code. Report only places where the code does something other than
the task says, or where a requirement is missing. Do not report style, missing tests or ideas. Do not edit files.
Finish with one JSON object and nothing after it: {"findings": [{"requirement": "exact words of the task",
"problem": "what the code does instead", "file": "path"}]}. Use an empty list if the change meets the task.'''


def choose(rows):
    """Every wrong result, and right ones of the same tickets first. The order says nothing about the verdict."""
    pick = random.Random(2412)
    wrong = [r for r in rows if not r['hidden']]
    tasks = {r['task'] for r in wrong}
    right = sorted((r for r in rows if r['hidden']), key=lambda r: (r['set'], r['task'], r['mode']))
    pick.shuffle(right)
    right.sort(key=lambda r: r['task'] not in tasks)
    found = wrong + right[:RIGHT]
    pick.shuffle(found)
    return found


def patches(saved, name):
    """The change of every ticket in a saved set."""
    for row in events((saved / name / 'runs.jsonl').read_text()):
        patch = (saved / name / f"{row['run']}.diff").read_text(errors='replace')
        for number, key in enumerate(row['tickets'], 1):
            yield (row['mode'], key), quality.of_project(patch, number)


def answer(text):
    """The findings in the last JSON object of a reply, or None."""
    for start in [m.start() for m in re.finditer(r'\{\s*"findings"', text)][::-1]:
        try:
            return json.JSONDecoder().raw_decode(text[start:])[0]['findings']
        except ValueError:
            pass


def read(task, patch, repo, hidden, model):
    with tempfile.TemporaryDirectory(prefix='fw-reader-') as name:
        project = Path(name).resolve() / 'project'
        export(repo, task['base'], project)
        for section in quality.sections(patch):
            if not section['binary']:
                subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], cwd=project, input=section['text'], text=True,
                               check=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=name))
        (project / 'TASK.md').write_text(task['prompt'])
        (project / 'CHANGE.diff').write_text(patch)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CODEX'))}
        started = time.monotonic()
        run = subprocess.run(agent_command('claude', REQUEST, model, hidden), cwd=project, stdin=subprocess.DEVNULL, text=True,
                             env=dict(env, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1'), capture_output=True, timeout=1800)
        last = [e for e in events(run.stdout) if e.get('type') == 'result'][-1]
        return run.stdout, dict(findings=answer(last.get('result') or ''), exit=run.returncode,
                                seconds=round(time.monotonic() - started, 1), usd=last.get('total_cost_usd'))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('saved', 'clones', 'output'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--grades', nargs='+', required=True, help='SET=FILE with the rows of bench.quality')
    parser.add_argument('--tasks', nargs='+', type=Path, required=True)
    parser.add_argument('--hide', nargs='*', type=Path, default=[])
    parser.add_argument('--model', default='claude-sonnet-5-6')
    parser.add_argument('--most', type=int, default=100)
    args = parser.parse_args()
    tasks = {t['id']: t for file in args.tasks for t in json.loads(file.read_text())}
    rows, changes = [], {}
    for name, file in (g.split('=', 1) for g in args.grades):
        rows += [dict(r, set=name) for r in json.loads(Path(file).read_text())]
        changes |= {(name, *key): patch for key, patch in patches(args.saved, name)}
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = args.output / 'readings.jsonl'
    done = {r['number'] for r in events(log.read_text())} if log.exists() else set()
    hidden = [p.resolve() for p in [args.saved, args.clones, args.output, *args.hide]]
    for number, row in [(n, r) for n, r in enumerate(choose(rows), 1) if n not in done][:args.most]:
        raw, found = read(tasks[row['task']], changes[row['set'], row['mode'], row['task']], args.clones / 'ansible', hidden, args.model)
        (args.output / f'{number:02}.out').write_text(raw)
        with log.open('a') as stream:
            stream.write(json.dumps(dict(number=number, set=row['set'], mode=row['mode'], task=row['task'],
                                         solved=row['hidden'], **found)) + '\n')
        print(number, found['exit'], found['seconds'], found['usd'], flush=True)


if __name__ == '__main__':
    sys.exit(main())

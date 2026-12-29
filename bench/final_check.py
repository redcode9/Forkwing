"""Does the lead run the complete check? Rules: docs/tests/final-check.md.

python3.11 -m bench.final_check run --clones CLONES --venvs VENVS --tasks TASKS... --folder PRIVATE --previous SKILL --most 24 --hide FOLDER...
python3.11 -m bench.final_check grade --clones CLONES --venvs VENVS --tasks TASKS... --folder PRIVATE --output ROWS.jsonl
"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

from bench import quality
from bench.broken_results import Grader
from bench.hosted_check import events
from bench.trap_tickets import run, same_tasks
from bench.workflows import ROOT

PLAN = json.loads((ROOT / 'bench/manifests/final-check.json').read_text())
MODES = dict(previous='Forkwing 1.8.9', named='New version')
CALL = re.compile(r'python[\d.]*\s+\S*check\.py\s')
PART = re.compile(r'(^|\s)--(task|alone|help)\b')


def text_of(content):
    return content if isinstance(content, str) else ' '.join(
        p.get('text', '') for p in content or [] if isinstance(p, dict))


def complete(text):
    """True if the lead started a check that looks for old tests, and then saw a result of such a check.

    The result can come later, from a call that went to the background."""
    started = False
    for event in events(text):
        if event.get('parent_tool_use_id') or event.get('type') not in ('assistant', 'user'):
            continue
        content = event['message'].get('content')
        for part in content if isinstance(content, list) else ():
            if part.get('type') == 'tool_use':
                command = re.sub(r'''["'](\S*check\.py)["']''', r'\1', str(part['input'].get('command', '')))
                # What is in quotes belongs to the tests, so its options do not count.
                own = re.sub(r'"[^"]*"|\'[^\']*\'', '""', command)
                started |= any(not PART.search(own[m.start():].split('|')[0]) for m in CALL.finditer(own))
            elif part.get('type') == 'tool_result' and started:
                found = text_of(part.get('content'))
                if re.search(r'command\(s\), base \w+; logs', found) and 'Result: ' in found or \
                        re.search(r'(?m)^(\d+\t)?Result: ', found) and 'Changed (' in found:
                    return True
    return False


def chance(rows, better, other):
    """Fisher's exact one-sided test: how often would chance alone give `better` so many complete checks?"""
    first, second = ([r['complete'] for r in rows if r['mode'] == mode] for mode in (better, other))
    n, m, total = len(first), len(second), sum(first) + sum(second)
    return sum(comb(n, k) * comb(m, total - k) for k in range(sum(first), min(n, total) + 1) if total - k <= m) / comb(n + m, total)


def grade(args, tasks):
    work = args.folder / 'suites'
    work.mkdir(exist_ok=True)
    grader = Grader(args.clones.resolve() / 'ansible', args.venvs.absolute() / 'ansible/bin/python', work)
    runs = [json.loads(line) for line in (args.folder / 'runs.jsonl').read_text().splitlines()]

    def one(found):
        patch = (args.folder / f"{found['run']}.diff").read_text(errors='replace')
        broken = [key for n, key in enumerate(found['tickets'], 1) if grader.grade(
            (tasks[key], found['mode'], found['run'], quality.of_project(patch, n)))['broken'] != []]
        return dict(run=found['run'], group=found['trap'], round=found['round'], mode=found['mode'],
                    complete=complete((args.folder / f"{found['run']}.out").read_text(errors='replace')),
                    broken=broken, solved=found['solved'], tickets=found['tickets'], seconds=found['seconds'],
                    usd=found['usd'], exit=found['exit'], workers=found['workers'], leak=found['leak'])
    for key in sorted({k for r in runs for k in r['tickets']}):
        # First, so that no two threads grade them at once.
        grader.suite(tasks[key], 'base', tasks[key]['base'])
        grader.suite(tasks[key], 'reference', tasks[key].get('reference') or tasks[key]['fix'])
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one, runs))
    args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))
    for mode, name in MODES.items():
        mine = [r for r in rows if r['mode'] == mode]
        print(f"{name}: complete check {sum(r['complete'] for r in mine)} of {len(mine)}, tickets left broken "
              f"{sum(len(r['broken']) for r in mine)}, solved {sum(r['solved'] for r in mine)} of {sum(len(r['tickets']) for r in mine)}")
    print(f"chance {chance(rows, 'named', 'previous'):.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('run', 'grade'))
    for name in ('clones', 'venvs', 'folder'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--tasks', type=Path, nargs='+', required=True)
    parser.add_argument('--previous', type=Path, help='skills/forkwing of 1.8.9')
    parser.add_argument('--hide', type=Path, nargs='*', default=[], help='more folders the agent must not read')
    parser.add_argument('--most', type=int, default=24, help='sessions in this call')
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/tests/final-check.jsonl')
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    tasks = {t['id']: t for path in args.tasks for t in json.loads(path.read_text())}
    same_tasks(tasks, PLAN)
    if args.action == 'grade':
        return grade(args, tasks)
    if not args.previous or not (args.previous / 'SKILL.md').is_file():
        parser.error('--previous needs the skill folder of 1.8.9')
    run(args, tasks, PLAN, args.previous.resolve())


if __name__ == '__main__':
    main()

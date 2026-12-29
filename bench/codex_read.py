"""Read the saved Codex sessions. Rules: docs/tests/codex-check.md.

python3.11 -m bench.codex_read --folder PRIVATE [--output ROWS.jsonl]
"""
import argparse
import json
from pathlib import Path
import re

from bench.codex_check import dollars, usages
from bench.final_check import CALL, PART
from bench.hosted_check import events


def is_complete(command, output):
    """True for a check that looks for old tests and printed its result."""
    own = re.sub(r'"[^"]*"|\'[^\']*\'', 'TESTS', command)  # what is quoted belongs to the tests
    return any(not PART.search(re.split(r'[|;&]', own[m.start():])[0]) for m in CALL.finditer(own)) and \
        bool(re.search(r'command\(s\), base \w+; logs', output) and re.search(r'(?m)^Result: ', output))


def agents(text):
    """The lead's event stream names its own thread and the agents that it started."""
    lead, started = '', set()
    for event in events(text):
        item = event.get('item') or {}
        lead = event.get('thread_id') or lead if event.get('type') == 'thread.started' else lead
        if event.get('type') == 'item.completed' and item.get('tool') == 'spawn_agent' and item.get('status') == 'completed':
            started |= set(item.get('receiver_thread_ids') or [])
    return lead, started


def reports(text, count):
    """How many agents the lead heard from, and whether a complete check came after the last of them."""
    heard, checked = set(), False
    for event in events(text):
        load = event.get('payload') or {}
        item = load.get('item') or {}
        if load.get('type') == 'agent_message' and 'FINAL_ANSWER' in json.dumps(load.get('content')):
            heard.add(load.get('author'))
        if load.get('type') == 'item_completed' and item.get('command') and len(heard) >= count > 0:
            command = item['command'][-1] if isinstance(item['command'], list) else item['command']
            checked |= is_complete(command, str(item.get('aggregated_output')))
    return len(heard), checked


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    rows = []
    for run in events((args.folder / 'runs.jsonl').read_text()):
        saved = args.folder / f"{run['run']}.sessions"
        lead, started = agents((args.folder / f"{run['run']}.out").read_text(errors='replace'))
        own, = saved.rglob(f'rollout-*{lead}.jsonl')
        back, checked = reports(own.read_text(errors='replace'), len(started))
        used = usages(saved)
        rows.append(dict(run, agents=len(started), reported=back, complete=checked, works=run['exit'] == 0 and back > 1 and checked,
                         tokens=sum(u['total_tokens'] for u in used), written=sum(u['output_tokens'] for u in used),
                         usd=round(sum(map(dollars, used)), 2)))
        print(rows[-1])
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()

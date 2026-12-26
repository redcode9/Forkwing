"""Read the saved Codex sessions. Rules: docs/codex-check.md.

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
    # Codex wraps commands in /bin/zsh -lc "...", with inner quotes escaped. What is quoted there belongs to the tests.
    own = re.sub(r'\\"[^"]*\\"|\'"\'"\'.*?\'"\'"\'', 'TESTS', command)
    return any(not PART.search(re.split(r'[|;&]', own[m.start():])[0]) for m in CALL.finditer(own)) and \
        bool(re.search(r'command\(s\), base \w+; logs', output) and re.search(r'(?m)^Result: ', output))


def lead(text):
    """What the lead's event stream shows: agents started, and a complete check after the first of them."""
    started, checked = set(), False
    for event in events(text):
        item = event.get('item') or {}
        if event.get('type') != 'item.completed':
            continue
        if item.get('type') == 'collab_tool_call' and item.get('tool') == 'spawn_agent' and item.get('status') == 'completed':
            started |= set(item.get('receiver_thread_ids') or [])
        if item.get('type') == 'command_execution' and started:
            checked |= is_complete(str(item.get('command')), str(item.get('aggregated_output')))
    return started, checked


def reported(folder, started):
    """Agents whose own saved session ends with a completed task."""
    return sum(any((e.get('payload') or {}).get('type') == 'task_complete' for e in events(path.read_text(errors='replace')))
               for path in folder.rglob('rollout-*.jsonl') if any(path.stem.endswith(name) for name in started))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    rows = []
    for run in events((args.folder / 'runs.jsonl').read_text()):
        saved = args.folder / f"{run['run']}.sessions"
        started, checked = lead((args.folder / f"{run['run']}.out").read_text(errors='replace'))
        used = usages(saved)
        back = reported(saved, started)
        rows.append(dict(run, agents=len(started), reported=back, complete=checked, works=run['exit'] == 0 and back > 1 and checked,
                         tokens=sum(u['total_tokens'] for u in used), written=sum(u['output_tokens'] for u in used),
                         usd=round(sum(map(dollars, used)), 2)))
        print(rows[-1])
    if args.output:
        args.output.write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from bench import small_lists as lists


FAKE = """#!/usr/bin/env python3
import json, sys
from pathlib import Path

root = Path(__file__).parent
named = Path('.agents/skills/forkwing/SKILL.md').is_file()
assert sys.stdin.read() == ''
assert sys.argv[1:7] == ['exec', '--json', '--ephemeral', '--ignore-user-config', '-s', 'workspace-write']
assert sys.argv[7:-1] == ['-m', 'gpt-6.3-astra', '--web-search', 'disabled', '--effort', 'medium']
assert sys.argv[-1].startswith(('$forkwing ' if named else '') + 'The folder tickets/')
assert Path('tickets/1.md').is_file() and not Path('hidden').exists() and not Path('reference').exists()
if not named and not (root / 'retry').exists():
    (root / 'retry').touch()
    sys.exit(1)
if named:
    for status in ('completed', 'completed', 'failed'):
        print(json.dumps(dict(type='item.completed', item=dict(type='collab_tool_call', tool='spawn_agent',
                         status=status, receiver_thread_ids=[status]))))
    print(json.dumps(dict(type='item.completed', item=dict(type='command_execution',
                     command='cat ' + str(root / 'cases/case-1/hidden/test.py')))))
for n in (10, 20):
    print(json.dumps(dict(type='turn.completed', usage=dict(input_tokens=n, cached_input_tokens=5, output_tokens=2))))
"""


class SmallLists(unittest.TestCase):
    def test_codex_stops_and_resumes(self):
        repo = Path(lists.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            top = Path(folder).resolve()
            case = top / 'cases/case-1'
            for name in ('base', 'tickets', 'hidden', 'reference'):
                (case / name).mkdir(parents=True)
            (case / 'base/app.py').touch()
            (case / 'tickets/1.md').touch()
            fake = top / 'codex'
            fake.write_text(FAKE)
            fake.chmod(0o700)
            args = ['small_lists', 'run', '--host', 'codex', '--cases', str(case.parent), '--old', str(repo),
                    '--new', str(repo), '--folder', str(top / 'private'), '--output', str(top / 'rows')]
            with patch.dict(os.environ, HOME=folder, PATH=f"{top}:{os.environ['PATH']}"), patch.object(sys, 'argv', args), \
                    patch.object(lists, 'hidden', return_value={'test': True}), patch('bench.quota.wait') as wait, \
                    patch.object(lists, 'run_host', wraps=lists.run_host) as run, redirect_stdout(StringIO()) as out:
                lists.main()
                self.assertIn('REPEAT', out.getvalue())
                lists.main()
                lists.main()
                wait.assert_not_called()
                self.assertEqual(run.call_count, 7)
                self.assertEqual(run.call_args.args[4], 1800)
            rows = list(map(json.loads, (top / 'rows').read_text().splitlines()))
            self.assertEqual(len({r['run'] for r in rows}), 6)
            for r in rows:
                self.assertEqual((r['input_tokens'], r['cached_input_tokens'], r['output_tokens'], r['tokens']), (30, 10, 4, 34))
                named = r['way'] != 'alone'
                self.assertEqual((r['leak'], r['workers']), (named, int(named)))
            self.assertIn('| Codex alone | 2 of 2 | 68 |', out.getvalue())
            self.assertIn("'near_alone': True, 'cheaper_than_old': False", out.getvalue())
            self.assertNotIn('$', out.getvalue())

    def test_codex_token_limits(self):
        for new, answer in ((15, True), (16, False), (None, None)):
            rows = [dict(way=way, tokens=n, right=True, workers=0, leak=False, seconds=1)
                    for way, n in [('alone', 12), ('old', 20), ('new', new)]]
            with redirect_stdout(StringIO()) as out:
                lists.report(rows, 'codex')
            self.assertIn(f"'near_alone': {answer}, 'cheaper_than_old': {answer}", out.getvalue())

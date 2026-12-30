import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bench import agent_host as host, every_agent as study
from bench.every_task import SUITE, TASKS
from bench.runner import digest


def rows():
    return [dict(task=t, rep=i, exit=0, solved=True, tokens=100, seconds=100, usd=4, errors=[])
            for t, i, w in study.plan(False) if w == 'plain']


class FixedTasks(unittest.TestCase):
    def test_freeze_and_schedule(self):
        self.assertEqual(study.PIN, digest(SUITE))
        self.assertEqual(tuple(SUITE), TASKS)
        for task in SUITE.values():
            self.assertNotIn('forkwing', task['prompt'].lower())
            self.assertLess(len(json.dumps([task[k] for k in ('prompt', 'base', 'dirty')])), 9000)
        for named in (True, False):
            ways = study.WAYS if named else study.WAYS[:2]
            self.assertCountEqual(study.plan(named), [(t, r, w) for t in TASKS for r in range(1, 4) for w in ways])

    def test_identical_request_and_install(self):
        for way in study.WAYS:
            with tempfile.TemporaryDirectory() as tmp:
                top = Path(tmp).resolve()
                case = SUITE['resume']
                env, link, prompt = host.setup(top, 'claude', way, case)
                self.assertEqual(prompt, ('/forkwing ' if way == 'named' else '') + case['prompt'])
                self.assertEqual(env['HOME'], str(top / 'home'))
                self.assertFalse(link.exists())
                self.assertNotIn('ANTHROPIC_API_KEY', env)
                work = top / 'project'
                guide = work / '.claude/skills/forkwing/SKILL.md'
                self.assertEqual(guide.exists(), way != 'plain')
                if guide.exists():
                    self.assertIn('--gate', guide.read_text())
                for name, text in case['dirty'].items():
                    self.assertEqual((work / name).read_text(), text)
                self.assertFalse((work / 'check.py').exists())

    def test_rules(self):
        plain, test = rows(), rows()
        self.assertEqual(study.decision(plain, test[:-1]), 'incomplete')
        self.assertEqual(study.decision(plain, [*test, test[0]]), 'incomplete')
        for r in test:
            r.update(usd=3, tokens=110, seconds=110)
        self.assertEqual(study.decision(plain, test), 'better')
        test[0]['tokens'] += 1
        self.assertEqual(study.decision(plain, test), 'worse')
        test[0].update(tokens=110, seconds=111)
        self.assertEqual(study.decision(plain, test), 'worse')
        test[0].update(seconds=110, usd=3.01)
        self.assertEqual(study.decision(plain, test), 'never worse')
        for r in test:
            r.update(usd=0, seconds=75)
        self.assertEqual(study.decision(plain, test), 'better')
        for r in plain:
            r['usd'] = 0
        test[0]['seconds'] = 76
        self.assertEqual(study.decision(plain, test), 'never worse')
        plain[4]['solved'] = False
        self.assertEqual(study.decision(plain, test), 'better')
        test[0]['solved'] = False
        self.assertEqual(study.decision(plain, test), 'worse')
        test[0]['tokens'] = None
        self.assertEqual(study.decision(plain, test), 'unknown')

    def test_log_and_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'runs.jsonl'
            row = dict(rows()[0], host='pi', model='fixture', local=True, way='plain', synthetic=False, named=False,
                       exit='interrupted', solved=False, suite=study.PIN, broken=None, loaded=None, checked=None)
            study.save(log, row)
            self.assertFalse(study.read(log)[0]['solved'])
            row.update(exit=0, solved=True, broken=[], loaded=False, checked=False)
            study.save(log, row, finish=True)
            self.assertEqual(study.read(log), [row])
            self.assertIn('pi | fixture (local) | plain | 1 / not measured', '\n'.join(study.table([row])))
            study.save(log, row)
            with self.assertRaises(ValueError):
                study.read(log)

    def test_refusal_precedes_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(host, 'binary', return_value=['pi']), \
                patch.object(host, 'isolation', side_effect=RuntimeError), patch.object(study, 'run_host') as launch:
            with self.assertRaises(RuntimeError):
                study.trial(dict(host='pi', model='test', task='wish', way='plain'),
                            'http://127.0.0.1:8000/v1', Path(tmp) / 'log')
            launch.assert_not_called()
        for url in ('https://example.org/v1', 'http://127.0.0.1:9@host/v1', 'http://127.0.0.1:0/v1'):
            with self.assertRaises(SystemExit), patch('sys.stderr'):
                study.main(['--run', '--host', 'pi', '--model', 'test', '--url', url])

    def test_timeout_keeps_usage_and_test_failures(self):
        message = dict(type='message_end', message=dict(role='assistant', usage=dict(totalTokens=42)))
        timeout = subprocess.TimeoutExpired('fixture', 600, output=json.dumps(message).encode())
        with tempfile.TemporaryDirectory() as tmp, patch.object(host, 'binary', return_value=['pi']), \
                patch.object(host, 'isolation', return_value=[]), patch.object(study, 'run_host', side_effect=timeout), \
                patch.object(study, 'grade', return_value=dict(failed=['position'], broken=['test_board.py'])):
            log = Path(tmp) / 'log'
            row = dict(host='pi', model='fixture', task='caller', rep=1, way='plain')
            study.trial(row, 'http://127.0.0.1:8000/v1', log)
            self.assertEqual(json.loads(log.read_text()), row)
            self.assertEqual((row['solved'], row['exit'], row['tokens']), (False, 'timeout', 42))
            self.assertEqual((row['failed'], row['broken']), (['position'], ['test_board.py']))

    def test_codex_worker_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            top = Path(tmp)
            folder = top / 'home/.codex/sessions'
            folder.mkdir(parents=True)
            data = dict(input_tokens=42, cached_input_tokens=10, output_tokens=8)
            event = dict(payload=dict(type='token_count', info=dict(total_token_usage=data)))
            text = '\n'.join(map(json.dumps, [
                dict(type='thread.started', thread_id='lead'),
                dict(type='item.completed', item=dict(tool='spawn_agent', status='completed',
                                                      receiver_thread_ids=['child'])),
                dict(type='turn.completed', usage=data)]))
            (folder / 'rollout-lead.jsonl').write_text(json.dumps(event))
            self.assertIsNone(host.receipt('codex', 'fixture', text, top)['tokens'])
            (folder / 'rollout-child.jsonl').write_text(json.dumps(event))
            self.assertEqual(host.receipt('codex', 'fixture', text, top)['tokens'], 100)

    def test_resume_never_retries_a_reserved_session(self):
        def fake(row, url, path):
            row.update(exit='interrupted', solved=False, errors=['interrupted'])
            study.save(path, row)
            if row['rep'] == 1 and row['task'] == 'spelling':
                raise KeyboardInterrupt

        with tempfile.TemporaryDirectory() as tmp, patch.object(host, 'STORE', Path(tmp)), \
                patch.object(study, 'verify'), patch.object(host, 'dry_run'), patch.object(study, 'report'), \
                patch.object(study, 'trial', side_effect=fake):
            argv = ['--run', '--host', 'pi', '--model', 'test']
            for count in (1, 2):
                with self.assertRaises(KeyboardInterrupt):
                    study.main(argv)
                self.assertEqual(len(study.read(Path(tmp) / 'runs.jsonl')), count)
            with self.assertRaises(SystemExit):
                study.main([*argv, '--named'])

    def test_usage_and_activation(self):
        def read(name, *events):
            return host.receipt(name, 'fixture', '\n'.join(map(json.dumps, events)), Path('unused'))
        cmd = 'python3 .agents/skills/forkwing/scripts/check.py --all'
        pi = read('pi', dict(type='tool_execution_start', toolName='bash', args=dict(command=cmd)),
                  dict(type='message_end', message=dict(role='assistant', usage=dict(totalTokens=50, cost=dict(total=.1)))),
                  dict(type='agent_end'))
        self.assertEqual((pi['tokens'], pi['usd'], pi['loaded'], pi['checked']), (50, .1, False, True))
        step = dict(type='step_finish', part=dict(tokens=dict(input=8, output=2, reasoning=1,
                                                              cache=dict(read=4, write=3)), cost=.2))
        tool = dict(type='tool_use', part=dict(tool='skill', state=dict(input=dict(name='forkwing'))))
        oc = read('opencode', step, tool, step)
        self.assertEqual((oc['tokens'], oc['usd'], oc['loaded'], oc['checked']), (36, .4, True, False))
        tool['part']['tool'] = 'task'
        self.assertIsNone(read('opencode', step, tool)['tokens'])
        self.assertIsNone(read('claude')['usd'])
        self.assertIsNone(read('codex', dict(type='turn.completed', usage=dict(input_tokens=42)))['tokens'])

"""The optional helpers from the command line, and the plan that the engine makes."""
import io
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / 'skills/forkwing/scripts'
sys.path.insert(0, str(SCRIPTS))
from core.engine import compatible_batch, conflict, graph  # noqa: E402
from core.failures import digest  # noqa: E402
from core.handoff import encode, handoff  # noqa: E402
from core.repository import context_batch, python_imports, reusable_hashes  # noqa: E402


def fixture(name):
    return json.loads((ROOT / f'tests/fixtures/{name}.json').read_text())


def helper(command, request, cwd=ROOT, exit=0):
    run = subprocess.run([sys.executable, SCRIPTS / 'forkwing.py', command], input=json.dumps(request), cwd=cwd, capture_output=True, text=True, timeout=20)
    if run.returncode != exit:
        raise AssertionError(f'exit {run.returncode}, not {exit}: {run.stderr}')
    return json.loads(run.stdout)


class Plan(unittest.TestCase):
    deps = {'a': [], 'b': [], 'c': [], 'd': ['a']}
    times = {'a': 1, 'b': 2, 'c': 10, 'd': 1}

    def order(self, times):
        nodes = [dict(id=k, needs=needs, role='builder', reads=[], writes=[], resources=[], risk='low', output=k, checks=['test'],
                      **({'estimated_ms': times[k]} if k in times else {})) for k, needs in self.deps.items()]
        return list(graph(dict(schema_version=1, nodes=nodes)))

    def test_the_longest_remaining_work_goes_first(self):
        for times in ({}, {'c': 10}, dict.fromkeys(self.deps, 1)):
            self.assertEqual(self.order(times), list('abcd'))
        self.assertEqual(self.order(self.times), list('cabd'))
        self.assertEqual(self.order(dict(self.times, d=10))[0], 'a')
        for wrong in (0, -1, True, 1.5, '2'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                self.order({'a': wrong})

    def test_a_batch_has_three_places_at_most(self):
        nodes = {k: dict(resources=[], reads=[], writes=[]) for k in range(33)}
        weights = dict.fromkeys(nodes, 1)
        self.assertEqual(compatible_batch(nodes, range(4), weights, 3, True), [0, 1, 2])
        for eligible, slots in ((range(33), 3), (range(4), 4)):
            with self.assertRaises(ValueError):
                compatible_batch(nodes, eligible, weights, slots, True)

    def test_the_search_beats_taking_the_heaviest_first(self):
        rng, total, better = random.Random(1081), 0, 0
        for _ in range(500):
            weights = {i: rng.randint(1, 10) for i in range(10)}
            nodes = {i: dict(writes=[], reads=[], resources=rng.sample(range(7), rng.randint(1, 3))) for i in weights}
            order, simple = sorted(nodes, key=lambda k: (-weights[k], k)), []
            for k in order:
                if len(simple) < 3 and not any(conflict(nodes[k], nodes[j], True) for j in simple):
                    simple.append(k)
            found, first = (sum(weights[i] for i in batch) for batch in (compatible_batch(nodes, order, weights, 3, True), simple))
            self.assertGreaterEqual(found, first)
            total, better = total + found, better + (found > first)
        self.assertEqual((better, total), (147, 11303))

    def test_who_works_on_a_shared_file(self):
        state = fixture('state')

        def plan():
            return [[action['action'], action['task']] for action in helper('decide', state)['actions']]

        self.assertEqual(plan(), [['spawn', 'api'], ['spawn', 'ui']])
        for node in state['plan']['nodes']:
            if node['id'] in ('api', 'ui'):
                node['writes'].append('orders.py')
        self.assertEqual(plan(), [['local', 'api']])
        state['states']['api'] = 'running'
        self.assertEqual(plan(), [['wait', None]])
        state['states']['api'] = 'verified'
        self.assertEqual(plan(), [['local', 'ui']])


class Reports(unittest.TestCase):
    def test_a_timeout_and_a_missing_event(self):
        ledger = fixture('ledger')
        complete = helper('explain', ledger)
        self.assertEqual((complete['usage']['total'], complete['timeline'][2]['kind']), (21, 'timeout'))
        del ledger['events'][2]
        gap = helper('explain', ledger)
        self.assertEqual((gap['missing'], gap['usage']), (1, None))

    def test_a_handoff_keeps_the_scope_and_is_shorter(self):
        state = fixture('state')
        packet = handoff(state)
        node = next(n for n in state['plan']['nodes'] if n['id'] == packet['task'])
        for key in ('reads', 'writes', 'checks', 'resources', 'risk'):
            self.assertEqual(packet[key], node[key])
        self.assertLess(len(encode(packet)), len(encode(state)))
        raw = b''.join(b'test_%04d ... ok\n' % i for i in range(1000)) + b'FAIL: test_permissions\nAssertionError: expected 403\nFAILED (failures=1)\n'
        preview = digest(io.BytesIO(raw), 1)
        self.assertIn('FAIL: test_permissions', preview['excerpts'])
        self.assertEqual(preview['exit_code'], 1)
        self.assertLess(len(encode(preview)), len(raw))

    def test_only_changed_files_are_sent_again(self):
        with tempfile.TemporaryDirectory() as root:
            paths = [f'f{i:03}.txt' for i in range(100)]
            for name in paths:
                Path(root, name).write_text(f'synthetic content {name}\n' * 20)
            first = context_batch(dict(root=root, paths=paths))['files']
            Path(root, paths[0]).write_text('changed\n')
            full = context_batch(dict(root=root, paths=paths))
            again = context_batch(dict(root=root, paths=paths, hashes=reusable_hashes(first)))
        changed = {f['path']: f['content'] for f in again['files'] if not f['unchanged']}
        self.assertEqual(list(changed), paths[:1])
        self.assertEqual({**{f['path']: f['content'] for f in first}, **changed}, {f['path']: f['content'] for f in full['files']})
        self.assertLess(len(encode(again)), len(encode(full)))

    def test_imports_of_our_own_scripts(self):
        expected = {
            'forkwing.py': 'handoff engine models contracts adapters failures repository local ledger issue review recommend javascript session',
            'core/session.py': '', 'core/contracts.py': '', 'core/repository.py': '',
            'core/recommend.py': 'models eligibility', 'core/eligibility.py': 'local', 'core/review.py': 'contracts issue repository',
            'core/issue.py': 'contracts engine', 'core/javascript.py': 'repository', 'core/ledger.py': 'contracts coordinator',
            'core/local.py': 'contracts', 'core/coordinator.py': 'contracts engine policy', 'core/models.py': 'contracts',
            'core/failures.py': 'contracts handoff', 'core/adapters.py': 'models coordinator contracts',
            'core/engine.py': 'contracts policy models', 'core/handoff.py': 'contracts engine', 'core/policy.py': 'models contracts'}
        for path, modules in expected.items():
            with self.subTest(path):
                found = python_imports(dict(root=SCRIPTS, path=path))
                self.assertEqual((set(found['paths']), found['truncated']), ({f'core/{m}.py' for m in modules.split()}, False))


class Review(unittest.TestCase):
    def review(self, passes, source, verdict='approve', exit=0, **extra):
        """Commit a change, ask for the packet, then give it a verdict."""
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', '-c', 'commit.gpgsign=false', *args],
                                               cwd=root, text=True, stderr=subprocess.DEVNULL).strip()

            git('init', '-q')
            file, commits = Path(root, 'orders.py'), []
            for text in ('x = 1\n', source):
                file.write_text(text)
                git('add', '.')
                git('commit', '-qm', 'change')
                commits.append(git('rev-parse', 'HEAD'))
            request = dict(schema_version=1, base=commits[0], candidate=commits[1], scope=['orders.py'], required=['external'],
                           author='author', rollback='Discard the checkout', risks=['none'], **extra)
            draft = helper('review', request, root, exit=1)
            self.assertFalse(draft['passed'])
            request['review'] = dict(reviewer='reviewer', digest=draft['digest'], verdict=verdict,
                                     checks=[dict(id='external', command=['python', 'check.py'], exit=exit)])
            self.assertEqual(helper('review', request, root, exit=int(not passes))['passed'], passes)
            self.assertEqual(git('status', '--porcelain'), '')

    def test_approve_reject_and_a_failed_check(self):
        self.review(True, 'x = 2\n')
        self.review(False, 'x = 2\n', verdict='reject')
        self.review(False, 'x = 2\n', exit=1)

    def test_code_that_does_not_parse_is_blocked_when_asked(self):
        self.review(False, 'def broken(:\n', python_syntax=True)
        self.review(True, 'def good(): return 2\n', python_syntax=True)

    def test_a_required_function_must_stay(self):
        for source, passes in (('pass\n', False), ('def app(): return 42\n', True)):
            self.review(passes, source, python_syntax=True, python_keep={'orders.py': ['app']})


if __name__ == '__main__':
    unittest.main()

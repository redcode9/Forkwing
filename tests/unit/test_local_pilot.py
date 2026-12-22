import json
import unittest
from pathlib import Path

from bench.common_host import working_in
from bench.local_pilot import MANIFEST, conflicts, prepare, record, usage


def stream(*items):
    return ('\n\n'.join('data: ' + json.dumps(x) for x in items) + '\n\ndata: [DONE]\n\n').encode()


def edit(path, tool='edit'):
    return dict(choices=[dict(index=0, delta=dict(tool_calls=[dict(
        index=0, function=dict(name=tool, arguments=json.dumps(dict(filePath=path))))]))])


def call(session, *items, parent=None, tokens=(10, 2)):
    done = dict(choices=[], usage=dict(prompt_tokens=tokens[0], completion_tokens=tokens[1]))
    return dict(session=session, parent=parent, status=200, request={}, body=stream(*items, done))


def result(calls, exit=0, files=None):
    return dict(arm='A', exit=exit, seconds=1.5, calls=calls, leftovers=0,
                result=dict(files=files or {'cli.py': 'new'}, extra=['test_cli.py']))


class UsageTests(unittest.TestCase):
    def test_a_timeout_never_exceeds_the_limit(self):
        limit = MANIFEST['limits']['seconds']
        raw = dict(calls=[], exit='timeout', seconds=limit + .4, leftovers=0, result=dict(extra=[]))
        self.assertEqual(record(raw, 'passed')['seconds'], limit)

    def test_counts_lead_worker_and_title(self):
        row = record(result([call('s'), call('w', parent='s'), call('s')]), 'passed')
        self.assertEqual((row['tokens'], row['tokens_complete'], row['workers']), (36, True, 1))

    def test_missing_usage_makes_the_total_unknown(self):
        silent = dict(call('s'), body=stream(dict(choices=[])))
        for broken in (silent, dict(session='s', request={}), dict(error='OSError'), dict(silent, status=500)):
            row = record(result([call('s'), broken]), 'passed')
            self.assertIsNone(row['tokens'])
            self.assertFalse(row['tokens_complete'])

    def test_plain_json_answer(self):
        body = json.dumps(dict(usage=dict(prompt_tokens=3, completion_tokens=4))).encode()
        self.assertEqual(usage(body), (3, 4))

    def test_timeout_is_a_failure_with_its_tokens(self):
        row = record(result([call('s')], exit='timeout'), 'passed')
        self.assertFalse(row['success'])
        self.assertEqual((row['outcome'], row['tokens']), ('timeout', 12))

    def test_extra_files_are_reported_but_not_a_violation(self):
        row = record(result([call('s')]), 'passed')
        self.assertTrue(row['success'])
        self.assertFalse(row['critical'])
        self.assertEqual(row['extra_files'], ['test_cli.py'])


class ConflictTests(unittest.TestCase):
    def test_only_two_sessions_on_one_file_conflict(self):
        self.assertFalse(conflicts([call('s', edit('/p/a.py')), call('s', edit('/p/a.py'))]))
        self.assertFalse(conflicts([call('s', edit('/p/a.py')), call('w', edit('/p/b.py'))]))
        self.assertFalse(conflicts([call('s', edit('/p/a.py', 'read')), call('w', edit('/p/a.py'))]))
        self.assertTrue(conflicts([call('s', edit('/p/a.py')), call('w', edit('a.py', 'write'))], '/p'))

    def test_arguments_split_across_chunks(self):
        def part(name, text):
            return dict(choices=[dict(index=0, delta=dict(tool_calls=[dict(
                index=0, function=dict(name=name, arguments=text))]))])
        split = call('w', part('edit', '{"filePa'), part(None, 'th": "/p/a.py"}'))
        self.assertTrue(conflicts([call('s', edit('/p/a.py')), split]))


class SettingsTests(unittest.TestCase):
    def test_every_arm_gets_the_same_sampling(self):
        a = prepare(dict(model='fixture', temperature=1, max_tokens=9999, stream=True), 'risk', 2)
        b = prepare(dict(model='fixture', stream=True), 'risk', 2)
        for key in ('temperature', 'seed', 'max_tokens', 'stream_options'):
            self.assertEqual(a[key], b[key])
        self.assertNotEqual(a['seed'], prepare({}, 'risk', 1)['seed'])

    def test_manifest_is_exploratory(self):
        self.assertFalse(MANIFEST['preregistered'] or MANIFEST['held_out'])
        self.assertEqual(MANIFEST['arms']['D']['revision'], MANIFEST['arms']['E']['revision'])


class CleanupTests(unittest.TestCase):
    def test_only_processes_below_the_run_home(self):
        listing = 'p10\nfcwd\nn/tmp/fw-1/project\np11\nfcwd\nn/tmp/fw-10\np12\nfcwd\nn/Users/me\n'
        self.assertEqual(working_in(listing, Path('/tmp/fw-1')), {10})


if __name__ == '__main__':
    unittest.main()

import unittest

from bench.opencode_lifecycle import (CATEGORIES, billed, cancellation_report, compare,
                                      denial_layer, identity_report, metering_report,
                                      role_of, tool_outputs, usage_for)

PARENT = billed(usage_for('parent', 0))
CHILD = billed(usage_for('CHILD-A', 0))
TITLE = billed(usage_for('title', 0))
LEDGER = [('title', TITLE), ('parent', PARENT), ('child', CHILD)]


def session(parent_id, usage, model='parent'):
    info = {'role': 'assistant', 'modelID': model}
    if usage:
        info['tokens'] = {'input': usage['input'], 'output': usage['output'],
                          'reasoning': usage['reasoning'],
                          'cache': {'read': usage['cache_read'], 'write': 0}}
    return {'parent_id': parent_id, 'export': {'messages': [{'info': info, 'parts': []}]}}


def request(role, model, own, parent=None):
    headers = {'x-session-id': own}
    if parent:
        headers['x-parent-session-id'] = parent
    return role, model, headers


class MeteringTest(unittest.TestCase):
    def test_missing_telemetry_is_never_a_match(self):
        report = metering_report(LEDGER, [], [session(None, None)])
        for source in ('run_json_vs_parent', 'export_parent', 'export_children',
                       'export_all_sessions_vs_all'):
            self.assertEqual(set(report[source].values()), {'unobserved'}, source)
        self.assertEqual(report['title_usage'], 'unobserved')

    def test_usage_mismatch_and_missing_auxiliary_call(self):
        sessions = [session(None, PARENT), session('root', CHILD, 'child')]
        report = metering_report(LEDGER, [], sessions)
        self.assertEqual(set(report['export_parent'].values()), {'exact'})
        self.assertEqual(set(report['export_all_sessions_vs_all'].values()), {'undercount'})
        self.assertEqual(report['title_usage'], 'missing')
        high = dict(PARENT, input=PARENT['input'] + 1)
        self.assertEqual(compare(PARENT, high)['input'], 'overcount')
        report = metering_report(LEDGER, [], [session(None, high), sessions[1]])
        self.assertEqual(report['title_usage'], 'unobserved')

    def test_each_turn_has_distinct_nonzero_categories(self):
        first, second = billed(usage_for('parent', 0)), billed(usage_for('parent', 1))
        for key in CATEGORIES:
            self.assertTrue(0 < first[key] < second[key])


class IdentityTest(unittest.TestCase):
    def test_child_with_an_unexpected_model(self):
        requests = [request('parent', 'parent', 'root'),
                    request('child', 'parent', 'worker', 'root')]
        report = identity_report(requests, [session(None, PARENT)], '')
        self.assertFalse(report['child_on_pinned_model'])
        self.assertTrue(report['child_requests_name_parent_session'])

    def test_missing_child_and_unlinked_child(self):
        parent = request('parent', 'parent', 'root')
        self.assertEqual(identity_report([parent], [], '')['status'], 'unobserved')
        stray = request('child', 'child', 'root', 'other')
        self.assertFalse(identity_report([parent, stray], [], '')
                         ['child_requests_name_parent_session'])

    def test_roles_come_from_what_the_host_sends(self):
        self.assertEqual(role_of({'x-parent-session-id': 'root'}, {'tools': [1]}), 'child')
        self.assertEqual(role_of({}, {'tools': [1]}), 'parent')
        self.assertEqual(role_of({}, {}), 'title')


class IsolationTest(unittest.TestCase):
    def test_layers_are_distinguished(self):
        self.assertEqual(denial_layer(True, ''), 'not denied')
        self.assertEqual(denial_layer(False, None), 'unobserved')
        self.assertEqual(denial_layer(False, 'unrelated failure'), 'unobserved')
        self.assertEqual(denial_layer(False, 'zsh:1: operation not permitted: x'),
                         'outer sandbox')
        self.assertEqual(denial_layer(False, 'The user rejected permission'), 'host permission')

    def test_stored_errors_count_as_tool_results(self):
        part = {'type': 'tool', 'callID': 'call', 'state': {'error': 'refused'}}
        stored = [{'export': {'messages': [{'parts': [part]}]}}]
        self.assertEqual(tool_outputs(stored), {'call': 'refused'})


class CancellationTest(unittest.TestCase):
    ready = {'attached': 2, 'detached': 1}

    def test_orphaned_descendant_is_reported(self):
        report = cancellation_report(self.ready, {'attached': 1, 'detached': 1}, -15)
        self.assertTrue(report['host_exited'])
        self.assertFalse(report['descendants_exited'])
        self.assertTrue(report['detached_control_survived'])

    def test_tree_never_seen_is_unobserved(self):
        empty = {'attached': 0, 'detached': 0}
        self.assertEqual(cancellation_report(empty, empty, 0), {'status': 'unobserved'})


if __name__ == '__main__':
    unittest.main()

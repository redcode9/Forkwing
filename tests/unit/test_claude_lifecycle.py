import unittest
from unittest.mock import patch

from bench.claude_lifecycle import (CATEGORIES, CHILD_PROMPT, Provider, cancellation_verdict,
                                    compare, denial_layer, identity_verdict, metering_verdict,
                                    probe, request_role)

USAGE = {name: 10 for name in CATEGORIES}
MODEL_USAGE = {field: 20 for field in CATEGORIES.values()}


def record(role, model, agent=None, **extra):
    return dict(role=role, model=model, agent_id=agent, session_id='s', usage=USAGE, **extra)


def records(child='claude-haiku-5-5'):
    return [record('parent', 'claude-sonnet-5-6'), record('child', child, 'a1')]


class Identity(unittest.TestCase):
    def test_expected_child(self):
        events = [dict(subtype='task_started', task_id='a1')]
        verdict = identity_verdict(records(), events)
        self.assertTrue(verdict['child_model_as_requested'])
        self.assertTrue(verdict['child_has_agent_id_header_parent_lacks_it'])
        self.assertTrue(verdict['agent_id_matches_stream_task_id'])

    def test_child_with_unexpected_model(self):
        verdict = identity_verdict(records('claude-sonnet-5-6'), [])
        self.assertFalse(verdict['child_model_as_requested'])

    def test_missing_telemetry_is_unobserved(self):
        verdict = identity_verdict(records()[:1], [])
        for name in ('child_model_as_requested', 'child_has_agent_id_header_parent_lacks_it',
                     'agent_id_matches_stream_task_id', 'session_id_shared',
                     'stream_resolved_model_matches_wire'):
            self.assertIsNone(verdict[name], name)


class Metering(unittest.TestCase):
    def test_exact_under_and_over(self):
        for reported, expected in ((10, 'exact'), (9, 'under'), (11, 'over')):
            got = compare(USAGE, dict(USAGE, input_tokens=reported))
            self.assertEqual(got['input_tokens'], expected)

    def test_usage_mismatch_when_child_is_left_out(self):
        events = [dict(type='result', usage=USAGE, modelUsage={'m': MODEL_USAGE})]
        verdict = metering_verdict(records(), events)
        self.assertEqual(set(verdict['result_usage_vs_server'].values()), {'under'})
        self.assertEqual(set(verdict['result_usage_vs_parent_only'].values()), {'exact'})
        self.assertEqual(set(verdict['model_usage_vs_server'].values()), {'exact'})

    def test_missing_telemetry(self):
        for events in ([], [dict(type='result')]):
            verdict = metering_verdict(records(), events)
            self.assertEqual(set(verdict['result_usage_vs_server'].values()), {None})
            self.assertEqual(set(verdict['model_usage_vs_server'].values()), {None})

    def test_aborted_usage_is_counted_separately(self):
        attempts = [record('parent', 'm', aborted=True), record('parent', 'm')]
        events = [dict(type='result', modelUsage={'m': {f: 10 for f in CATEGORIES.values()}})]
        verdict = metering_verdict(attempts, events)
        self.assertEqual(verdict['model_usage_vs_server']['input_tokens'], 'exact')
        self.assertEqual(verdict['model_usage_vs_server_with_aborted']['input_tokens'], 'under')


class Cancellation(unittest.TestCase):
    def test_clean_exit_with_surviving_detached_control(self):
        verdict = cancellation_verdict({20: 10, 21: 20}, {}, {30: 20}, {30: 1})
        self.assertTrue(verdict['child_exited_within_deadline'])
        self.assertTrue(verdict['grandchild_exited_within_deadline'])
        self.assertTrue(verdict['detached_control_survived'])

    def test_orphaned_descendant(self):
        verdict = cancellation_verdict({20: 10, 21: 20}, {21: 1}, {30: 20}, {})
        self.assertTrue(verdict['child_exited_within_deadline'])
        self.assertFalse(verdict['grandchild_exited_within_deadline'])

    def test_tree_never_seen_is_unobserved(self):
        for before in ({}, {20: 10}, {20: 10, 21: 11}):
            verdict = cancellation_verdict(before, {}, {}, {})
            self.assertIsNone(verdict['child_exited_within_deadline'])
            self.assertIsNone(verdict['grandchild_exited_within_deadline'])
            self.assertIsNone(verdict['detached_control_survived'])


class Isolation(unittest.TestCase):
    def test_name_the_denying_layer(self):
        refused = dict(error=True, text='zsh: operation not permitted: /x')
        guard = dict(error=True, text='This agent is isolated in the worktree /w.')
        self.assertEqual(denial_layer(False, 'a', refused, {'a'}), 'host_permission')
        self.assertEqual(denial_layer(False, 'a', refused, set()), 'outer_sandbox')
        self.assertEqual(denial_layer(False, 'a', guard, set()), 'host_worktree_guard')
        self.assertEqual(denial_layer(True, 'a', None, None), 'not_denied')

    def test_no_result_is_not_a_denial(self):
        self.assertIsNone(denial_layer(False, 'a', None, set()))
        self.assertIsNone(denial_layer(False, 'a', dict(error=True, text=''), None))


class ScriptedProvider(unittest.TestCase):
    def test_roles_come_from_the_prompt_not_host_labels(self):
        tools = [dict(name='Agent', input_schema=dict(properties=dict(subagent_type={})))]
        parent = dict(messages=[dict(content='go')], tools=tools)
        child = dict(messages=[dict(content=CHILD_PROMPT)], tools=tools)
        self.assertEqual([request_role(r) for r in (parent, child, {})],
                         ['parent', 'child', 'aux'])

    def test_failed_attempt_carries_no_usage(self):
        provider = Provider('k', [], [dict(kind='fail')])
        request = dict(model='m', messages=[dict(content=CHILD_PROMPT)])
        self.assertEqual(provider.answer(request, {})[0], 529)
        self.assertEqual(provider.answer(request, {})[0], 200)
        self.assertNotIn('usage', provider.records[0])
        self.assertIn('usage', provider.records[1])

    def test_unsupported_platform_refused(self):
        with patch('bench.claude_lifecycle.sys.platform', 'linux'):
            with self.assertRaises(RuntimeError):
                probe('/does/not/matter')


if __name__ == '__main__':
    unittest.main()

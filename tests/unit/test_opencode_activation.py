import unittest
from bench.opencode_activation import MARKER, INERT_MARKER, observation, verdict


class MarkerTest(unittest.TestCase):
    def test_only_the_matching_result_counts(self):
        message = {'role': 'user', 'content': MARKER, 'tool_call_id': 'call_fixture'}
        request = {'messages': [message]}
        self.assertTrue(observation(request)['body_leaked'])
        message['role'] = 'tool'
        self.assertTrue(observation(request)['skill_content_seen'])
        message['tool_call_id'] = 'another_call'
        self.assertFalse(observation(request)['skill_content_seen'])

    def test_controls_require_exact_condition_and_no_leakage(self):
        message = {'role': 'tool', 'tool_call_id': 'call_fixture'}
        cases = {'real': MARKER, 'inert': INERT_MARKER, 'absent': 'Skill "forkwing" not found.'}
        for content in [*cases.values(), 'unrelated error', MARKER + INERT_MARKER]:
            message['content'] = content
            state = dict(tool_requested=True, **observation({'messages': [message]}))
            for arm, expected in cases.items():
                self.assertEqual(verdict(arm, state) == 'completed', content == expected)
                self.assertNotEqual(verdict(arm, dict(state, body_leaked=True)), 'completed')
        self.assertFalse(observation({'messages': [message, message]})['matching_result_seen'])

    def test_stream_requests_skill_only_when_declared(self):
        from bench.opencode_activation import response_chunks
        declared, stream = response_chunks({'tools': [{'type': 'function', 'function': {'name': 'skill'}}]}, True)
        self.assertTrue(declared)
        self.assertIn('call_fixture', stream)
        self.assertIn('[DONE]', stream)
        self.assertNotIn('call_fixture', response_chunks({}, True)[1])

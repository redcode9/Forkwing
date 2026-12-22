import unittest
from bench.opencode_activation import MARKER, skill_result


class MarkerTest(unittest.TestCase):
    def test_only_detects_skill_content_not_prompt(self):
        message = {'role': 'user', 'content': MARKER, 'tool_call_id': 'call_fixture'}
        request = {'messages': [message]}
        self.assertFalse(skill_result(request))
        message['role'] = 'tool'
        self.assertTrue(skill_result(request))
        message['tool_call_id'] = 'another_call'
        self.assertFalse(skill_result(request))

    def test_stream_requests_skill_only_when_declared(self):
        from bench.opencode_activation import response_chunks
        declared, stream = response_chunks({'tools': [{'type': 'function', 'function': {'name': 'skill'}}]}, True)
        self.assertTrue(declared)
        self.assertIn('call_fixture', stream)
        self.assertIn('[DONE]', stream)
        self.assertNotIn('call_fixture', response_chunks({}, True)[1])

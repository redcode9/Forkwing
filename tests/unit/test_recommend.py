import sys
import unittest

sys.path.insert(0, 'skills/forkwing/scripts')
from core.recommend import recommend
from tests.fixtures.local_controls import request


class RecommendationTests(unittest.TestCase):
    def test_choice_and_reversible_override(self):
        data = request()
        self.assertEqual(recommend(data, now=120)['model'], 'b')
        self.assertEqual(recommend(dict(data, override='a'), now=120)['model'], 'a')
        self.assertEqual(recommend(data, now=120)['model'], 'b')
        self.assertIsNone(recommend(dict(data, override='unknown'), now=120)['model'])

    def test_insufficient_evidence_keeps_only_safe_default(self):
        data = request()
        data['options'][1].update(independent_tasks=2, accepted=2)
        data['options'][2].update(task='fix')
        self.assertEqual(recommend(data, now=120)['model'], 'a')
        data['options'][0]['observation']['loopback_proxy'] = True
        self.assertIsNone(recommend(data, now=120)['model'])

    def test_hard_constraints_apply_to_overrides(self):
        for key, value in [('remaining_tokens', 1), ('ram_available_bytes', 0),
                           ('session', 'old'), ('identity', 'different'), ('permitted', False)]:
            data = request()
            data['options'][1]['observation'][key] = value
            self.assertIsNone(recommend(dict(data, override='b'), now=120)['model'])
        for key, value in [('latency_ms', 76), ('cost_units', 5), ('measured_pin', 'old')]:
            data = request()
            data['options'][1][key] = value
            self.assertIsNone(recommend(dict(data, override='b'), now=120)['model'])

    def test_bad_evidence_does_not_replace_default(self):
        for bad in (dict(held_out=False), dict(comparable=False), dict(accepted=True),
                    dict(accepted=501), dict(task='other'), dict(cost_units=-1)):
            data = request()
            data['options'] = data['options'][:2]
            data['options'][1].update(bad)
            self.assertEqual(recommend(data, now=120)['reason'], 'keep_default')
        data = request()
        data['options'].append(data['options'][0])
        with self.assertRaises(ValueError):
            recommend(data, now=120)

    def test_command_is_advisory_and_expires(self):
        import json
        import subprocess
        import time

        data = request()
        for row in data['options']:
            row['policy']['policy_observed_at'] = row['observation']['observed_at'] = time.time()
        command = [sys.executable, 'skills/forkwing/scripts/forkwing.py', 'recommend-local']
        def run():
            return json.loads(subprocess.check_output(command, input=json.dumps(data).encode()))
        self.assertEqual(run()['model'], 'b')
        data['options'][0]['observation']['observed_at'] = 1
        self.assertEqual(run()['reason'], 'default_unavailable')

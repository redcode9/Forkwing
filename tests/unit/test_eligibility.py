import sys
import unittest

sys.path.insert(0, 'skills/forkwing/scripts')
from core.eligibility import eligible


def fixture():
    scope = dict(session='fresh', provider='llamacpp', model='tiny')
    pin = 'sha256:' + 'a' * 64
    policy = dict(**scope, local_only=True, egress_denied=True, policy_observed_at=100,
                  remote_fallback=False, model_pin=pin, max_age_seconds=60,
                  min_ram_bytes=1024, min_vram_bytes=512)
    observed = dict(**scope, observed_at=100, egress_verified=True, available=True,
                    loaded=True, permitted=True, identity=pin, runtime_local=True,
                    loopback_proxy=False, ram_available_bytes=2048, vram_available_bytes=1024)
    return policy, observed


class EligibilityTests(unittest.TestCase):
    def test_all_fields_required(self):
        policy, observed = fixture()
        self.assertTrue(eligible(policy, observed, now=120))
        for record in (policy, observed):
            for key in list(record):
                value = record.pop(key)
                with self.subTest(key=key):
                    self.assertFalse(eligible(policy, observed, now=120))
                record[key] = value

    def test_fail_closed(self):
        policy, observed = fixture()
        for change in (dict(session='stale'), dict(provider='remote'), dict(model='wrong'),
                       dict(ram_available_bytes=80), dict(egress_verified=False), dict(available=False),
                       dict(loaded=False), dict(permitted=False), dict(loopback_proxy=True),
                       dict(runtime_local=None), dict(identity='sha256:' + 'b' * 64),
                       dict(ram_available_bytes=None), dict(vram_available_bytes=None),
                       dict(observed_at=1), dict(observed_at=121)):
            with self.subTest(change=change):
                self.assertFalse(eligible(policy, dict(observed, **change), now=120))
        for change in (dict(egress_denied=False), dict(remote_fallback=True), dict(model_pin=None)):
            self.assertFalse(eligible(dict(policy, **change), observed, now=120))

    def test_strict_types_and_boundaries(self):
        policy, observed = fixture()
        self.assertTrue(eligible(policy, observed, now=160))
        self.assertFalse(eligible(policy, observed, now=161))
        self.assertFalse(eligible(policy, dict(observed, ram_available_bytes=True), now=120))
        self.assertFalse(eligible(dict(policy, policy_observed_at=0), observed, now=120))
        self.assertFalse(eligible(policy, dict(observed, vram_available_bytes=511), now=120))
        self.assertFalse(eligible(policy, observed, now=float('nan')))

"""Opt-in local model checks for trusted, independent host observations."""
import math
import re

from .local import SERVERS


def _time(value):
    return type(value) in (float, int) and 0 <= value < 2**53 and math.isfinite(value)


def eligible(policy, observation, *, now):
    """Callers must authenticate both inputs and enforce network restrictions."""
    if not isinstance(policy, dict) or not isinstance(observation, dict):
        return False
    if policy.get('provider') not in tuple(SERVERS):
        return False
    for field in ('session', 'provider', 'model'):
        expected = policy.get(field)
        if not isinstance(expected, str) or not expected.strip() or observation.get(field) != expected:
            return False
    age = policy.get('max_age_seconds')
    if not _time(now) or not _time(age) or age == 0:
        return False
    for timestamp in (policy.get('policy_observed_at'), observation.get('observed_at')):
        if not _time(timestamp) or not 0 <= now - timestamp <= age:
            return False
    if (policy.get('local_only') is not True or policy.get('egress_denied') is not True
            or policy.get('remote_fallback') is not False):
        return False
    required = ('egress_verified', 'available', 'loaded', 'permitted', 'runtime_local')
    if any(observation.get(k) is not True for k in required) or observation.get('loopback_proxy') is not False:
        return False
    pin = policy.get('model_pin')
    if not isinstance(pin, str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', pin) or observation.get('identity') != pin:
        return False
    for resource in ('ram', 'vram'):
        minimum = policy.get(f'min_{resource}_bytes')
        available = observation.get(f'{resource}_available_bytes')
        if type(minimum) is not int or type(available) is not int or not 0 <= minimum <= available:
            return False
    return True

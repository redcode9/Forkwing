"""Synthetic verified-input shapes for offline tests and replays."""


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


def option(name, cost, latency=50, n=500, accepted=490):
    policy, observed = fixture()
    policy['model'] = observed['model'] = name
    pin = 'sha256:' + name[0] * 64
    policy['model_pin'] = observed['identity'] = pin
    observed['remaining_tokens'] = 4096
    return dict(policy=policy, observation=observed, task='review', latency_ms=latency,
                cost_units=cost, comparable=True, held_out=True,
                independent_tasks=n, accepted=accepted, measured_pin=pin)


def request():
    return dict(session='fresh', provider='llamacpp', task='review', default='a',
                tokens=4096, max_latency_ms=75, max_cost_units=4, floor=.88,
                options=[option('a', 3), option('b', 1), option('c', 2, 20)])


if __name__ == '__main__':
    import json
    import time
    data = request()
    for row in data['options']:
        row['policy']['policy_observed_at'] = row['observation']['observed_at'] = time.time()
    print(json.dumps(data))

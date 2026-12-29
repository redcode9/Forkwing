# Fixed, cheapest or evidence-based selection

Run `python3.11 -m bench.local_routing` from the repository. This test exercises the [recommendation rule](../../skills/forkwing/references/local-models.md#request-a-recommendation) with simulated review tasks. No provider, token meter or billing account participates.

The [simulation](../../bench/local_routing.py) uses seed 1081 for 1,000 independent decisions. All options pass the same hardware, context and permission constraints. The fixed default has success probability .98 at three units. The cheapest costs one unit and has probability .80 or .97 with equal probability. A third option costs two units and has probability .96. Independent held-out Bernoulli samples supply counts for each option. The alternatives have 10, 500 or 1,000 observations, chosen uniformly per decision. The default has 1,000. The evaluator uses one new uniform random draw shared by all three policies per decision. The floor is .88. See the [statistical assumptions](research.md#choosing-a-local-model-for-a-task).

| Policy | Accepted / 1,000 | Total units | Model below floor | Kept default | Simulated p95 ms |
|---|---:|---:|---:|---:|---:|
| Fixed | 979 | 3,000 | 0 | 1,000 | 50 |
| Cheapest eligible | 881 | 1,000 | 514 | 0 | 50 |
| Recommendation | 967 | 2,037 | 0 | 348 | 50 |

In this sample the recommendation used 963 fewer units than fixed and lost 12 accepted tasks. It used 1,037 more units than cheapest. The default and recommendation both avoided below-floor choices in this simulation. No policy improved tail latency. On macOS arm64 with Python 3.11, one in-process run measured 85 µs on first call, 12.71 µs warm median and 14.33 µs warm p95 over the next 999 calls. Measurements exclude process startup, telemetry, external verification and model execution. The simulated times are inputs. Do not extrapolate the probabilities or timing to actual models.

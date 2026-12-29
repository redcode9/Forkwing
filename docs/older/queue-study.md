# Synthetic queue study

Run `python3 bench/queue_study.py` to reproduce this opt-in simulation. It compares serial, greedy and the production bounded conflict search on the same jobs for each seed. All jobs arrive at time zero. Parallel policies have three slots and reserve declared resources until completion. On average, half of generated jobs additionally claim one shared bottleneck. The search maximizes the sum of noisy duration estimates, with ties following the existing implementation. Durations are uniformly 2–20 time units. Estimates add uniformly sampled integer noise from −8 to 8, clamped to 1. Jobs are not retried.

For seeds 1081–1180, 24 jobs per seed, the mean per-run results follow.

| Policy | p95 wait | Jobs waiting over 50 | Makespan | Wasted work | Integration failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Serial | 252.93 | 20.58 | 262.13 | 27.16 | 2.56 |
| Greedy | 125.90 | 11.43 | 137.12 | 27.16 | 2.56 |
| Bounded search | 125.86 | 11.43 | 137.08 | 27.16 | 2.56 |

Wait is arrival to start. The p95 is nearest rank within a run, then averaged across runs. The starvation count uses the arbitrary 50-unit threshold, not proof of indefinite starvation. Integration failures are independently assigned to jobs in the synthetic generator. All work on those jobs is counted as wasted, with no retry. Thus these two metrics are identical by construction across policies and do not model real integration conflicts. Timing excludes scheduling overhead, startup, integration time and changing arrivals. These results characterize this workload only. They are not model, agent, or production performance measurements.

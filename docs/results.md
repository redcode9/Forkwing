# Local benchmark results

This snapshot comes from `python3.11 bench/public_results.py`, run with Node 22.18 or newer and Git on PATH. It runs the three local benchmarks and writes [results.json](results.json). Timing numbers change between runs; see the JSON for the current snapshot. The benchmarks use fixed synthetic inputs, not production workloads or agent trials.

The compact fixtures measured 1,558 to 860 UTF-8 bytes for a full state and a handoff, and 17,072 to 4,081 bytes for a test log and its failure preview. Each comparison is one synthetic example. These byte counts do not establish token savings or costs; other inputs may behave differently.

The latency benchmark measures actual local execution with synthetic fixtures: 200 warm function calls and 20 new CLI processes per operation, after one warmup. The JSON reports median and nearest-rank p95 milliseconds. Process measurements include startup; results depend on the machine and environment.

The synthetic lab validated eight projects: all eight deliberately failing bases failed and all eight reference solutions passed. This checks fixture behavior, not agent performance. The lab does not exercise real concurrent changes, a network server, or a TypeScript compiler. See [lab.md](lab.md) and [benchmarks.md](benchmarks.md) for methods and limitations.

## Comparison status

| Workflow | Measured agent runs in the five-arm comparison | Cost per success |
|---|---:|---|
| Native | 0 | Unknown |
| Superpowers | 0 | Unknown |
| Oh My OpenAgent | 0 | Unknown |
| Forkwing generic | 0 | Unknown |
| Forkwing adaptive | 0 | Unknown |

The [dry run](comparison.md) schedules 8 tasks × 3 repetitions × 5 workflows.
A schedule is not an experiment. The [native exercise](validation.md) was a separate feasibility check.
No competitor ranking follows from these data.

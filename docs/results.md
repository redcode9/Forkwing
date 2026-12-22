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

## Incremental context

One of 100 files changed between requests. The comparison uses the same updated files
for each strategy. Counts include compact UTF-8 JSON requests, responses, paths,
hashes and trailing newlines. The prior response remains available locally.

| Original lines per file | Full read | All hashes | Selective hashes |
|---|---:|---:|---:|
| 1 | 16,424 B | 20,077 B | 16,424 B |
| 20 | 69,092 B | 20,077 B | 20,077 B |

On the short files, sending all hashes increased traffic by 22.24%. The selector
skipped them. On the longer files the second exchange shrank by 70.94%.
Run `python3.11 bench/incremental.py` to reproduce the [snapshot](incremental.json).
This synthetic check reconstructs requested content. It does not measure model
quality, dependency discovery, disk I/O savings or token usage.

## Python import suggestions in v1.1.0

Run `python3.11 bench/imports.py` from the checkout. The command compared suggestions for 10 Forkwing source files with 23 manually listed direct local imports. It found all 23 and returned no extra paths. The [development benchmark](../bench/imports.py) now checks 25 imports across 11 files. This is a regression check on Forkwing itself. Accuracy on unseen repositories and effects on token use remain unknown.

## Development evidence

See the [experiment log](experiments.md) for public source replays, scheduler and routing ablations, and the five-objective comparison protocol.

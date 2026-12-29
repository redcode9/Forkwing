# Evidence and decisions · v1.0.0

The current list with 136 papers is in [Papers behind Forkwing](../papers.md).

Reviewed primary abstracts on 2026-12-21. These findings motivate tests. No published effect size is a Forkwing measurement.

| Finding and scope | Optimization and implementation | Check and decision |
|---|---|---|
| [Beyond the Model](https://arxiv.org/abs/2609.32459) found model and task interactions across ten Qwen and DeepSeek models. | Select guidance in handoff by task and scoped evidence. | Test overrides, unknown and conflicting identity. Keep family-based tuning off. |
| [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296) found coordination gains depend on decomposability across six benchmarks. | Compare serial cost with startup, exchange, parallel and integration time in decide. | CSV isolation and overhead tests. Keep local fallback. No extrapolation from finance to coding. |
| [The Complexity Trap](https://arxiv.org/abs/2508.21433) found masking older observations competitive with summarization in SWE-agent. | Bound failure excerpts and refer to original artifacts. | Test byte limits, failed status and omissions. Keep opt-in. A log preview is only a proxy for history masking. |
| [SWE-agent](https://arxiv.org/abs/2405.15793) studied how the agent interface affects issue resolution. | Expose repository navigation and scoped extracts as deterministic calls. | Temporary Git tests and timing. Retain the tools, evaluate solve rates separately. |
| [RouteLLM](https://arxiv.org/abs/2406.18665) learned cost-sensitive routing from preference data. | Filter authorized candidates and require comparable task quality before minimizing cost. | Test provider boundaries and missing measurements. Defer learned routing until coding data exists. |

## Calibration experiment

Pair minimal and guided runs by task, model, tools, host, permissions and budget. Randomize order.
Freeze the selection rule and a practical improvement margin before evaluating unseen tasks.
Report paired differences with intervals, including failures. Compare estimated quality bands
with hidden-test outcomes. Record a scoped recommendation only if held-out evidence supports it.
No such study has been run here. Generic guidance remains available for ablation.

## Duration-weighted task priority

[Topcuoglu, Hariri and Wu](https://disco.ethz.ch/courses/fs14/seminar/paper/Jochen/4.pdf) prioritize tasks using an upward rank in HEFT. Forkwing tests one simplification for identical slots. A task's rank is its estimated duration plus the largest successor rank, or just its duration at a leaf. This omits communication weights and HEFT processor placement. [Kim et al.](https://arxiv.org/abs/2512.08296) motivate measuring coordination overhead separately when moving from simulated jobs to agents.

Run `python3.11 bench/scheduling.py`. Seed 1081 generates 500 graphs with ten tasks each. Each earlier task independently becomes a prerequisite with probability 0.2. True durations are uniform integers from 1 to 100 simulated milliseconds. Two slots run ready tasks to completion. The baseline uses unit weights. Noisy estimates multiply durations by a uniform factor from 0.5 to 1.5, rounded to at least one. Shuffled estimates randomly permute the actual durations within a graph.

| Estimates | Faster graphs | Tied | Slower | Total simulated ms |
|---|---:|---:|---:|---:|
| Unit weights | 0 | 500 | 0 | 139,039 |
| Exact | 305 | 114 | 81 | 135,083 |
| Noisy | 279 | 118 | 103 | 135,951 |
| Shuffled | 181 | 103 | 216 | 140,111 |

The shuffled estimates increased aggregate completion time. Even exact estimates lost on 81 graphs. Keep duration estimates optional. This simulation exercises graph priority only. It excludes permission checks, conflicts, estimation time, startup, handoffs, integration, model quality and billing. Reject promotion if held-out end-to-end trials lose the benefit after including those costs.

## Confirmatory study design

[Agarwal et al.](https://arxiv.org/abs/2108.13264) motivate reporting uncertainty across tasks and runs. The current offline checker stratifies by task class. Tasks sharing a repository may be correlated. Before a multi-repository confirmation, validate repository-level resampling and preregister the family of comparisons. Measure high versus low dependency fan-out separately, matching difficulty. Count coordination tokens consistently across hosts and compare shared-file conflicts with a serial baseline so waiting cannot masquerade as better coordination.

## Experimental policies

See the [conflict graph and routing ablations](experiments.md) for assumptions, counterexamples and measured overhead. The [repository-level bounds](comparison.md#joint-competitive-analysis) address correlated task outcomes under independent repository sampling.

## Choosing a local model for a task

[RouteLLM](https://arxiv.org/abs/2406.18665) investigates cost-sensitive routing. [Why LLM Routing Is Hard](https://arxiv.org/abs/2612.26120) investigates statistical barriers with repeated evaluations. Our test asks whether requiring a simultaneous lower quality bound reduces subfloor choices relative to the cheapest eligible option, while spending fewer synthetic units than a fixed choice. Reject that hypothesis on this workload if either comparison fails. A loss of accepted tasks still counts against the method.

For a single prespecified task class and K options, use the existing lower bound of wins/n minus sqrt(log(K/0.05)/(2n)). A union bound covers a single fixed family of K one-sided comparisons under independent task outcomes. Repeated attempts on a repository are not independent tasks. The guarantee does not cover adaptive reuse, multiple task classes, distribution shifts or all 1,000 decisions jointly. Abstain from an automatic change if the evidence is missing. See the [synthetic results](local-routing.md).

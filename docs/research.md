# Evidence and decisions · 1.0.0-rc.1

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

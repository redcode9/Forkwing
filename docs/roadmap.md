# Roadmap

| Priority | Implemented and checked locally | Remaining evidence |
|---|---|---|
| 1 · Outcomes | [Five-arm plan](comparison.md), verified upstream tag targets and mixed Git hash formats, paired differences, task-level intervals and [efficiency thresholds](comparison.md#efficiency-confirmation) | Verify plugin activation, pin the actual candidate, extend the [macOS offline driver](comparison.md#offline-adapter-rehearsal-on-macos) with independently metered live adapters, authorize spending and run the pilot. Freeze new tasks for confirmation. |
| 2 · Guidance | [Offline calibration](calibration.md) with separate splits and leave-one-out sensitivity | Collect observed-model results and assess uncertainty before deploying a recommendation. |
| 3 · Hosts | [Codex and OpenCode discovery, Claude plugin validation](compatibility.md), local probes | Verify child identity, cost limits, cancellation and write isolation per runtime. |
| 4 · Recovery | [Staged integration](recovery.md), linked worktree, 1,000-file snapshot, interrupted cleanup and concurrent edit tests | Existing-file replacement needs exclusive access. Rename and deletion patches remain unsupported. |
| 5 · Context | [Incremental reads](../skills/forkwing/references/repository.md), direct Python import checks, exact deduplication and [wire-size benchmark](results.md) | Check dependency recall and actual token consumption on unseen repositories. |

## Next validation steps

- Verify [local catalog recognition](../skills/forkwing/references/local-models.md) with live Ollama, LM Studio and llama.cpp installations. Measure context size alongside follow-up reads and acceptance rates.
- Test Claude Opus 5.6 and Sonnet 5.6 against their respective predecessors on matched tasks. Keep default effort and explicit effort arms separate. Record tool calls, retries, successful checks and measured usage before changing routing.
- Replace the workflow comparison with measured outcome charts only after eligible head-to-head runs.

## Current experiments

The [experiment log](experiments.md) covers two public release pairs, bounded conflict search, routing uncertainty and the [joint statistical test](comparison.md#joint-competitive-analysis). Keep the new policies opt-in until independent trials include startup, integration and failure costs. Reserve different repositories for confirmation.

See the [development goal](goal.md) and [research decisions](research.md). No matched competitor runs have been recorded.

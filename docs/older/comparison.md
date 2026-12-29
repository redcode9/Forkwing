# Five-arm comparison plan

Run `python3.11 bench/compare.py --dry-run` to print the seeded schedule. A is native, B Superpowers, C Oh My OpenAgent, D Forkwing generic, and E Forkwing adaptive. The schedule is a plan, not measured performance. The existing smoke and pilot remain separate.

The manifest deliberately leaves the native revision, model, host, token limit and cost limit unset. Review and pin each actual upstream and configuration before a campaign. Preflight requires exact observed skill inventories and finite positive budgets; a driver must independently verify revisions, isolation and enforcement. No live driver or spending estimate, or usage coverage measurement is provided. Live execution is disabled.

Compare matched tasks and repetitions only after validating their provenance and complete observations. Report same-host comparisons separately from cross-host comparisons: host, model, tooling and configuration differences confound the latter. Missing usage or prices means cost and coverage are unknown, not zero. Do not infer savings from incomplete records.


Use `python3.11 bench/compare.py --results records.jsonl` for offline external records. Each JSON line must contain `task`, integer `rep`, `arm`, nonempty `host`, boolean `success`, and optionally nonnegative numeric `tokens` and `cost` (or null for unknown). Exactly one record for each planned task, repetition and arm is required. Invalid, duplicate, extra or missing records abort. Output separates complete blocks with one shared host from blocks spanning hosts, and includes counts of records with token and cost values; unknown values remain null. The importer validates structure and completeness, not provenance, isolation or measurement accuracy. Review those independently before interpreting any comparison.

Preflight requires a full lowercase 40- or 64-character commit pin for every arm and an exact match to independently observed revisions, as well as exact observed skills. These checks do not establish that a commit or host is trustworthy.

Add `--paired` to calculate offline E-minus-A/B/C/D differences with deterministic 95% percentile bootstrap intervals. The bootstrap resamples tasks and keeps all repetitions together. Failure rates include all runs; median seconds uses all runs. Tokens and cost per success divide total usage across all runs, including failures, by successful runs. Missing values or zero successes leave the affected estimate or interval unknown. An interval with no width is unknown too, because identical results in a few tasks do not prove equality. Records must also include `model`, the arm's `revision`, a shared per-block `provenance` identifier, and `seconds`. Pinned revisions and matching declared host, model and provenance are required for eligibility; declarations alone do not verify isolation or provenance. These descriptive results do not establish causal conclusions.

## Pilot readiness on 22 December 2026

The [source probe](../../bench/upstreams.py) checked the pinned Superpowers OpenCode V1 entry and the [OpenCode package](https://registry.npmjs.org/oh-my-opencode/5.1.172) for Oh My OpenAgent. Its `./dist/index.js` entry and tarball integrity differ from the [wrapper](https://registry.npmjs.org/oh-my-openagent/5.1.172) at the same commit, which depends on it and exposes `./index.js`. The updated probe verifies the exact archive before installing with lifecycle scripts disabled. The Node 20.19.0 install warned about the newer engine requirement of @opentui/core 0.9.19. Neither entry was executed by this check.

We reran all 120 [isolated rehearsal](#offline-adapter-rehearsal-on-macos) slots. The single test adapter passed 15 and failed 105 as expected. Token and cost coverage were both 0/120. The analysis returned inconclusive. All five workflows have since [started on one host](activation.md#which-workflows-start-on-the-same-host) with frozen versions. An exploratory pilot can now run on a [local model](../../bench/manifests/local-pilot.json) without paid inference. It has no money cost to compare, so it cannot satisfy the cost endpoint.

## Candidate revisions

On 22 December 2026 the Superpowers annotated tag resolved to the commit below. The explicit [oh-my-opencode 5.1.172 package](https://www.npmjs.com/package/oh-my-opencode/v/5.1.172) was available while npm and GitHub both pointed to 5.1.164 as latest. Use the specified version and recheck the resolved commit. The [offline activation preflight](activation.md) rejects inconsistent declarations. The [host check](activation.md#which-workflows-start-on-the-same-host) verified the loaded editions and offered review steps. Performed reviews must be observed in each run. Paid pilots stay blocked until a budget is approved.

The pilot manifest records the release targets [Superpowers v7.1.0](https://github.com/obra/superpowers/releases/tag/v7.1.0) at [522986d](https://github.com/obra/superpowers/commit/522986dabe61efd8bee711a6ffe30df679cf6195) and [Oh My OpenAgent v5.1.172](https://github.com/code-yeongyu/oh-my-openagent/releases/tag/v5.1.172) at [3b7f019](https://github.com/code-yeongyu/oh-my-openagent/commit/3b7f0196ad29d69bebef773d7a0b7a401be8ba4e). Both tag targets were checked against GitHub. D and E pin the same Forkwing v1.0.0 Git commit. A temporary source and package check verified both entry files. The current development skill differs from the release pin. Confirm the full SHA and actual loaded configuration before measurement. Do not mix different native hosts in a same-host analysis.

For paired metrics set tokens_complete and cost_complete independently to true only for fully covered runs including all workers and retries. All other states suppress the corresponding difference. The report includes valid counts per arm, sample count and seed. It uses 10,000 task-level draws. Intervals are exploratory. Use new tasks and class-stratified analysis for confirmation. The importer accepts externally collected data only. It cannot enforce live budgets or authenticate a run.

## Efficiency confirmation

The 120-run pilot explores feasibility. A confirmation needs at least 40 new tasks × 5 repetitions × 5 workflows (1,000 runs). Increase the number of tasks if the pilot indicates insufficient power. Keep the pilot results separate.

Freeze the tasks, acceptance tests, budget, tool permissions, host, model, effort, workflow versions and analysis before collecting data. Store the frozen task and evaluator revisions in the manifest alongside the schedule. Have an independent operator verify that tasks are unseen, including renamed copies, and that each run starts from a clean workspace. The importer can detect reused pilot IDs only.

Use a separate copy of the five-arm manifest. Pin all revisions, give D and E the same revision, fill all limits and set host, model and reasoning to nonempty strings. Add the following fields only when they describe the actual study.

| Manifest field | Required value |
|---|---|
| `scenario` | `"fixed-end-to-end"` |
| `synthetic` | `false` |
| `preregistered`, `held_out` | `true` for both |
| `categories` | Object mapping each task ID to its frozen task class |

For each JSONL record include the paired fields above, observed `skills` and `reasoning`, and explicit booleans for `critical`, `external_failure` and `synthetic`. All three must be false. Record `manifest` as the digest returned by `bench.runner.digest` on the parsed frozen manifest. Count all tokens as a positive integer, including failures, retries and child calls. Require `tokens_complete: true` for every workflow. Preserve failed attempts. Rerun a complete block after an infrastructure failure and keep the original logs for audit.

```sh
python3.11 bench/compare.py --manifest confirmation.json --results records.jsonl --efficiency
```

Inspect `efficiency.status`, `reasons` and `comparisons`. Invalid matrices abort. Missing evidence or missed margins leave the result inconclusive. The analysis gives each class equal weight and draws 10,000 paired bootstrap samples of tasks within classes, keeping repetitions together. For **each** of B and C, both conditions must hold.

- The lower 95% interval bound for E’s success rate minus the competitor’s exceeds −0.02.
- The upper 95% interval bound for E’s tokens per success divided by the competitor’s is below 0.85. An undefined denominator in any draw prevents a pass.

These are the efficiency margins from the [benchmark protocol](benchmarks.md). Passing allows review of a narrow efficiency claim on the declared workload. It cannot establish faster execution, lower bills or general superiority. The digest checks consistency with a supplied manifest. It cannot prove when the plan was frozen, authenticate observations or enforce spending limits.

## Offline adapter rehearsal on macOS

Use a trusted local Python 3.11 installation and Git. Choose a new output directory for each run. Run the native probes first. A host that prevents nested sandboxes can reject these commands. The driver stops if the native sandbox cannot start.

```sh
python3.11 bench/probe_isolation.py
python3.11 bench/isolated.py --output out/isolated-rehearsal
python3.11 bench/compare.py --manifest out/isolated-rehearsal/manifest.json --results out/isolated-rehearsal/runs.jsonl --efficiency
```

The example adapter fixes one greeting typo for every arm. Expect 15 passes and 105 assertion failures across 120 trials, with an inconclusive efficiency result. The arm labels exercise scheduling. No competitor, skill, model or billing service runs here.

Each trial uses a clean temporary Git checkout with verified fixture revisions. Python starts in isolated mode with a minimal environment. Before adapter code runs, the driver loads the macOS sandbox profile through libsandbox. It allows reads of the checkout, Python runtime and selected system paths. Network access, file writes and child launches are denied. A separate process checks the submitted replacements in a fresh directory. The native probes exercise denial, output bounds, timeout and independent scoring.

To test a trusted offline Python adapter, pass `--adapter path/to/adapter.py`. Read one JSON object with `prompt`, `arm` and `limits` from stdin. Write one JSON object to stdout, for example `{"patch":{"cli.py":"def greeting(): return 'Hello'\n"},"tokens":0,"cost":0}`. Each patch value replaces a complete existing file. Extra paths fail scope checks. Each stream must stay below 64 KiB. Adapter timeouts count as failures after five seconds. Invalid responses, declared usage above the rehearsal limit and infrastructure failures stop collection. A partial matrix cannot be scored.

Declared usage stays separate from measured tokens and cost, which remain unknown. The driver has no independent billing meter or live budget enforcement. The macOS interface is platform specific. Use only reviewed fixtures and adapters. These probes cannot certify containment of hostile code or protect evaluator logic against a malicious submission.

## Joint competitive analysis

Use `python3.11 bench/compare.py --manifest confirmation.json --results records.jsonl --competitive`. The joint analysis reuses the efficiency eligibility checks. Its estimands and bounds are separate. Freeze `analysis` as described below and `repositories` as a map from every task ID to its independent repository group. Combine forks, shared codebases and dependent projects into one group. Every record must include measured `cost` in a common currency, `cost_complete: true` and a boolean `conflict`. Define a conflict before collection, for example a competing edit requiring reconciliation. Log failed attempts, timeouts, reviews, retries and child usage. Fix deadlines, cap metering, scoring rules and exclusion criteria before the first run.

The paired estimates weight classes equally, then tasks equally within class, then repetitions equally within task. Each repository weight w is the sum of its task weights. Distinct repository groups must be independent. All dependence within a repository is allowed. The estimand concerns the prespecified workload distribution. If model updates or shared state couple repositories, these bounds cannot be used. The raw p50 and nearest-rank p95 times are descriptive. The latency test uses mean wall seconds per attempt. Cost and tokens per success divide weighted usage over all attempts by weighted acceptance. Conflicts use the fraction of attempts with a conflict.

[Hoeffding's inequality](https://people.eecs.berkeley.edu/~bartlett/courses/281b-sp08/13.pdf) and a union bound give a one-sided family confidence of at least 95% under these assumptions. Let r = sqrt(log(15 / 0.05) × sum(w²) / 2). Six paired bounds cover success, time and conflicts against B and C. Subtract 2r from success differences. Add 2r to conflict differences and 2r times the enforced seconds cap to latency differences. Nine marginal bounds cover success, tokens and cost in B, C and E. Use the adverse endpoint for each component, adding or subtracting r times its fixed range. For example, the token ratio upper bound is E tokens upper × baseline success upper divided by baseline tokens lower × E success lower. An unusable denominator yields null and blocks the claim.

Both competitors must independently clear all five thresholds. Require success lower bound above +0.05, token ratio upper below 0.85, cost ratio upper below 1 and latency and conflict upper differences below zero. No critical violations are allowed. The checker cannot establish that the submitted measurements are authentic.

**Choose the bound before collection.** Set `analysis` to `repository-hoeffding-v1` or `repository-betting-v1`. Both bound the same 15 means at 95% simultaneous confidence and apply the same thresholds. The betting method learns from the observed spread. It requires repositories drawn independently from one population, the same mix of task classes in every repository and a frozen repository order. The checker rejects an uneven mix. It cannot check how the repositories were sampled.

**Power limitation.** With Hoeffding and 40 equally weighted repositories, 2r is about 0.534. A measured 10-point success advantage alone needs over 4,563 repositories to clear the five-point margin. In a [simulation with a large advantage](power-screen.md), the betting method passed 766 of 1,000 studies at 300 repositories and none of the ties. Real effects may be smaller. Repetitions cannot substitute for independent repositories. Never switch methods in response to confirmation outcomes.

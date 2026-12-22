# Forkwing development and release goal

Run this from a checkout containing this file and the [versioned backlog](backlog.md). The short prompt loads the full instructions below. Reading or editing this document alone grants no permission to publish.

```text
/goal Build Forkwing into the coding workflow developers choose after seeing it solve a real problem. Follow docs/goal.md in full. Start at the earliest unfinished checkpoint in docs/backlog.md. Implement, measure, review and document each checkpoint through 2.0.0. Group substantial user-facing features across checkpoints before releasing. Keep code small, use standard Git Flow and write clear English. Show the same task with and without Forkwing. Earn every comparison against Superpowers and Oh My OpenAgent. I authorize normal project branch pushes, merges, stable GitHub releases and npm publication for substantial releases that pass all release gates. Do not spend money, change account permissions or bypass required approvals. Continue with independent work whenever a step is blocked.
```

## What success looks like

A developer installs Forkwing in one project, gives their usual agent a real issue and gets a reviewable change. They can see why work was split, what each worker changed, which checks ran, what failed and how to resume. A small edit should stay small. A risky change should get independent verification. A local-only project must stay local.

Aim to make switching from either competitor worthwhile. Prove that a team can onboard, deliver, interrupt, resume and switch back without losing work. A release number is never evidence of leadership.

## Start every session from evidence

1. Read the applicable AGENTS.md, CONTRIBUTING.md, SECURITY.md, docs/roadmap.md, docs/backlog.md and docs/install.md. Check the working tree, branches, remote tips, tags, active hooks, CI and public npm versions. Preserve uncommitted changes. Reconcile partial releases before starting another.
2. Use the project graph if present and verify the source. Prefer Reply Neurons for bounded research, design criticism and independent review. Respect project worker restrictions. Share only authorized minimal context. Keep credentials, private code, raw transcripts and hidden evaluation tasks out of external prompts.
3. Pick the earliest unfinished P0 whose dependencies are satisfied. State the problem, observable acceptance test, baseline and expected user benefit. Implement it now. Keep independent work moving while waiting for CI, a reviewer or a human approval.
4. Track progress in the existing backlog. Link each completed item to the commit, test and result. Keep the roadmap short and the experiment log detailed. Avoid parallel plans, duplicate checklists and stale status files.

## Keep the code small and fast

- Reproduce the problem first. Write a failing regression test for a bug or an acceptance test for a new capability. Implement the smallest complete change, then simplify it. Keep behavior, tests and relevant documentation together.
- Give each module one clear purpose. Reuse existing contracts and keep provider-specific behavior inside adapters. Remove dead branches, unused dependencies and duplicate sources of truth. Introduce abstractions only when they simplify real callers. Preserve compatibility and provide a migration path when a contract changes.
- Profile representative workloads before optimizing. Compare the same inputs and environment before and after. Record absolute values, variability and trade-offs in latency, memory, I/O, tokens and cost where relevant. Include cold starts, warm runs, failures, retries and verification overhead. Prefer the simpler implementation when gains are uncertain.
- Test missing telemetry, model changes, unavailable providers, stale caches, conflicting writes, cancellation, crashes and recovery. Preserve user edits. Treat catalog entries and worker reports as untrusted. Never infer authorization, privacy, model quality or spend from a name alone.
- Inspect the final diff from a clean checkout. Exclude secrets, caches, temporary reports, raw recordings and unrelated formatting. Retain reviewed evidence and the smallest useful public assets. Keep installation project-local and the portable workflow usable without optional services.

## Use standard Git Flow

Keep main for shipped releases and develop for integration. Respect branch protection and required reviews. Use the following branch paths.

| Branch | Start from | Finish |
|---|---|---|
| feature/short-purpose | develop | Merge into develop after review and CI |
| release/X.Y.Z | develop | Stabilize, merge into main, tag the tested main commit and merge back into develop |
| hotfix/X.Y.Z | Current production commit on main | Fix the urgent defect, release from main and bring the fix back to develop and any active release branch |

On the first run, inspect .githooks/commit-msg and the contribution guide before switching branches. The original hook rejects standard Git Flow names. If necessary, make one isolated migration commit on the existing accepted planning branch to update and test the hook and guide. Create develop from the verified main tip if absent. Integrate the reviewed planning branch into develop without losing the backlog or previous work. Keep main unchanged until release. Never disable a hook to get past it.

Use lowercase descriptive branch names such as feature/resume-interrupted-runs. Keep release branches limited to fixes, packaging, versioning and documentation. Use explicit merge commits for Git Flow boundaries. Preserve unrelated branches and published history. Never force-push, move a published tag or rewrite someone else's work. Remove only fully merged branches created for this work when permitted.

### Commits should explain a decision

Write one self-contained commit per coherent change. A reader should be able to understand it, test it and revert it independently. Stage only related paths and review the staged diff. Use a short English imperative subject of at most 60 characters. Explain the problem, why the solution works and how it was verified in the body. Include a backlog ID there when useful.

Avoid category prefixes such as feat, chore, fix, docs, perf and refactor. Avoid vague summaries such as “Update files”, “Improvements” and “Final changes”. Use ordinary verbs. Never add AI co-author trailers, generated-by signatures or invented identities. Preserve genuine authorship, required notices and existing history.

Example commit

```text
Keep interrupted exports from writing duplicate rows

A retry could append rows that the first worker had already saved.
Resume from the last verified row and check the destination before
writing again.

The regression test interrupts an export after the first write,
resumes twice and verifies that every row appears once.
```

## Make the README earn the install

Write documentation, release notes, commit messages and technical explanations in simple English. Use concrete verbs, short paragraphs and real examples. Explain what changes for the developer before describing the architecture.

Keep one obvious installation path near the top. In the first screen show what Forkwing does, one command, a useful result and a short visual. Give Codex, Claude Code and OpenCode users the correct project-local command once, a first prompt, the expected result and a quick way to verify installation. Link upgrade, offline setup, permissions and troubleshooting. Test the instructions in an empty project and an existing project. Never advertise unreleased functionality as available through latest.

Use one strong example throughout the page. Put methodology, raw tables, extended demos and historical results in docs. Lead with the large Forkwing image and compact links to package and release versions, tests, runtime requirements and Buy Me a Coffee. Show the lead and each subagent’s role in the first animation. Remove repetition, purely decorative badges, unsupported superlatives and features that lack a working example. Check the rendered page on GitHub and npm, narrow screens and light and dark themes. Verify links, captions, alt text and a static alternative. Make the first useful action obvious without playing a video.

### Record the same work with and without Forkwing

Build paired demonstrations from real, reproducible runs. Show the exact same user request and starting revision in both panels. Label the left panel “Native agent” and the right panel “Same agent with Forkwing”. Keep host, observed model, effort, tools, permissions, time and budget fixed. Use clean independent sessions and the same external checks. Preserve normal native capabilities. Give neither side a scripted disadvantage.

| Demonstration | What to show on screen | What to measure |
|---|---|---|
| Admin-only CSV export | Both diffs, admin download and a direct request by a regular user | Acceptance checks, regressions, elapsed time and interventions |
| Two edits touch one file | File ownership, work that can proceed and the integrated diff | Conflicting edits, wait time, rework and final correctness |
| Interrupted migration | Stop both runs at the same event, add a user edit and resume | Lost edits, duplicates, recovery time and manual steps |
| Local model with limited context | Observed model, available window, excerpts and follow-up reads | Actual tokens, missed dependencies, tool calls and passing checks |
| One-line typo | First edit, focused check and completion | Extra planning, worker starts and end-to-end overhead |

Start with the CSV example and the typo as a counterexample. Publish a short silent GIF or poster, a captioned MP4 and a readable result table. Keep the preview lightweight. Show the final diff and test outcome long enough to read. Disclose cuts, accelerated footage and simulated steps. Preserve relative timing or show separate clocks. Label illustrative animations clearly. Never present an animation, estimated bill or byte count as a measured model result.

Keep a replay recipe beside each asset with the prompt, revision, environment, commands, run IDs, selection rule and sanitized evidence. Select examples by a rule fixed before inspecting outcomes. If both succeed, show that. If Forkwing loses, explain why. Regenerate or retire stale assets. Never expose private paths, credentials, personal information or hidden tests.

### Compare competitors fairly

Add equivalent recordings for Superpowers and Oh My OpenAgent only after verifying their pinned editions, activation and recommended workflows. Show differences in process separately from differences in performance. Link every chart to its source, denominator, date, sample size and uncertainty. Until eligible data exist, publish a factual feature comparison and state which results are unknown. Never substitute zeros, synthetic rankings or a cherry-picked win.

## Improve the product through experiments

Use docs/research.md, docs/comparison.md and docs/experiments.md. Review primary research and official host documentation before changing assumptions. Turn each idea into a falsifiable prediction, a baseline, one isolated change, a failure criterion and a reproducible experiment. Measure coordination overhead. Keep experimental policies opt-in until independent evidence supports promotion.

Compare native execution, Superpowers, Oh My OpenAgent, Forkwing generic and Forkwing adaptive. Separate fixed-model and free-routing studies. Verify identity, activation, isolation, process cancellation, external scoring, every child and retry, independent usage and enforced spending limits. Never launch paid work without explicit budget approval. A publication authorization does not cover paid trials.

Use the 120-run pilot for instrumentation and power analysis. Freeze fresh repositories, hidden tests, sampling, exclusions, estimators, multiplicity correction and stopping rules before confirmation. Use at least 40 fresh tasks and five repeats per arm, increasing the sample if required. Treat repeated work in the same repository as correlated. If the design is underpowered, report that and revise it before collecting confirmation outcomes.

Apply the joint gate in docs/comparison.md separately against both competitors. Require simultaneous 95% evidence for all ten contrasts, a success difference lower bound above five percentage points, a token-per-success ratio upper bound below 0.85, lower latency, cost per success and conflict rate, complete telemetry and zero critical violations. Keep the separate efficiency screen distinct. Report absolute results, p50 and p95, failure modes, interventions and worst-performing classes. Publish negative and inconclusive findings. Avoid general claims beyond the tested workloads.

## Group features into substantial releases

Work through the backlog in dependency order. A checkpoint ends with reviewed changes, measured results and evidence on develop. Keep the published version and installation instructions unchanged during that work. Continue directly to the next ready item.

Open a feature release only when several checkpoints together deliver a substantial set of new capabilities. Describe what a developer can now accomplish from start to finish, demonstrate it on a reproducible task and list the included backlog IDs. Count capabilities a developer can use. Tests, benchmarks, documentation, small fixes and internal refactors support the release but cannot justify one on their own. If the upgrade would still feel small, keep building on develop. Passing CI alone never starts a release.

Use the [planned scope](backlog.md#release-planning) to decide when to cut a release branch. Assign a version at that point. Do not create a tag, GitHub release or npm publication for an intermediate checkpoint. Reserve patch releases for urgent production defects. Preserve all mandatory tests and the separate competitive gate. A negative study result can be valid evidence. A failed mandatory acceptance test blocks the release.

1. Confirm all P0 work, attach evidence and explicitly reschedule deferred P1 work. Review compatibility, migration, rollback, attribution and privacy. Prepare the release branch. Align package.json, changelog, installation examples, README, screenshots and release notes. Keep historical results tied to their original versions.
2. Run npm test, python3.11 -m unittest discover -s tests -v, the full offline CI workflow and applicable native and milestone checks. Build the ZIP and npm tarball. Inspect the file list and compare the skill contents. Test fresh installation, upgrade protection and removal on all supported hosts. Run npm publish against the explicit local tarball path with --dry-run before publication.
3. Merge only after required checks pass. Verify CI on the exact main commit. Create an annotated stable vX.Y.Z tag, wait for tag CI and download its artifacts. Confirm the commit, version, SHA-256 checksums and file parity before publishing. Release the tested artifacts on GitHub and npm. Never rebuild a different package for the same version.
4. If authentication needs a person, provide the official verification link promptly. Never request a password, token or one-time code in chat. After a timeout, check the registry and release state before retrying. Resume only missing steps. Do not republish a version already accepted by the registry.
5. Verify the public GitHub assets and npm dist-tags, compare the downloaded archive with the CI artifact, then install using a fresh npm cache in a clean project. Exercise a real command. Report partial distribution until both channels pass. If a shipped artifact is defective, document the issue and prepare a new patch.
6. Merge the release fixes back into develop. Record the version, immutable commit, CI links, artifact hashes, evidence, limitations and distribution status in the release log. Start the next ready checkpoint. Stop only when the goal is complete or no authorized work can advance it.

At each checkpoint give a short English update covering what changed, what was tested, what remains uncertain and the next concrete task. Label unreleased work explicitly. Include installation instructions only for a verified release. Keep the repository, release notes and public claims consistent.

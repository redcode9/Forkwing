# Forkwing delivery backlog

[Current capabilities](release-log.md) · [Experiment log](experiments.md) · [Comparison protocol](comparison.md) · [Release policy](../install.md#release-policy)

## Release planning

**Decision, 22 December 2026.** The owner left the choice of direction to the maintainer. We release the finished features without a claim of superiority. FW-27, FW-28 and FW-29 move out of this release, because [the joint gate is not feasible](power-screen.md#decision-for-the-paid-models-the-joint-gate-is-not-feasible) on well-specified tasks for one agent. We do not run the efficiency study either. The agent alone already uses fewer tokens there, so a pass would not help a developer. The next measurements cover work split between agents, interrupted work and smaller models. The gate and its thresholds stay as they are, and no release may claim to beat another workflow before it passes.

Versions through 1.10.1 are published on GitHub. Since 1.8.0 npm has 1.8.0, 1.8.3, 1.8.8, 1.8.10 and 1.10.0 only. Releases go in order: 1.10.2 or 1.11.0 follows 1.10.1. The headings below name the release that contains each group of work.

Release 1.7.0 brought together context selection and handoff (FW-18–21), host validation (FW-22–25), reversible workflow migration (FW-26) and a lighter skill and installation (part of FW-33). Show a developer moving an existing project into Forkwing, handing work to a fresh session, checking what ran and switching back with edits intact. Keep this work on develop until it delivers that complete workflow and passes the applicable gates.An earlier 1.7.0 candidate with only the context changes was held back before tagging. This release replaces it.

Minor releases preserve existing behavior unless a user opts in. Keep 2.0.0 for the stable orchestration contract, upgrade and rollback. Urgent production defects may still receive a patch. No milestone authorizes paid work.

**How to work this list.** Start with the first open P0 in the earliest unfinished checkpoint. P0 blocks the release containing that checkpoint. P1 can move only with a recorded reason, new target and updated scope. Each row has an ID, owner role, dependency, deliverable and reproducible acceptance test. Mark a box only after linking a commit, test and result in the release log. Owner roles describe responsibility, not assigned people. Keep raw credentials, model transcripts, private repository names and holdout solutions out of the log.

[Development evidence](release-log.md#release-log) distinguishes integration on develop from public distribution.

## v1.3.0 · Accountable runs

A maintainer can explain who did the work, what it cost and which checks actually ran.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-01](release-log.md#release-log) | P0 | Release | — | Verify release propagation. Reject a stale npm tag, wrong Git revision or changed archive. Install in a clean project for each supported host and record the time to availability. |
| [x] | [FW-02](release-log.md#release-log) | P0 | Runtime | — | Add a versioned run ledger with task, attempt, parent, observed identity, effort, timestamps, scope, tool outcomes and usage. Replay parent, child, retry, timeout and missing-event traces. Reject double charges and mark gaps unknown. |
| [x] | [FW-03](release-log.md#release-log) | P0 | Runtime | FW-02 | Implement a broker with atomic per-call, run and campaign reservations. Race two workers for the last allocation, simulate a crash, reconcile with independent meter records and prove no call starts without an enforceable ceiling. |
| [x] | [FW-04](release-log.md#release-log) | P0 | Hosts | FW-02, FW-03 | Implement one real host adapter with a controlled local provider. On a disposable checkout verify actual skill loading, fresh state, child identity, cancellation of descendants and write boundaries. Include a denied tool and an orphaned child. |
| [x] | [FW-05](release-log.md#release-log) | P1 | UX | FW-02 | Provide an explain command with a sanitized timeline, decisions and pending checks. Verify that seeded secrets, source text and private paths never appear. |

**Release evidence:** attach a redacted end-to-end trace and reconciliation report. A simulated provider alone cannot establish real billing coverage. Keep unsupported live modes disabled.

## v1.4.0 · From an issue to a reviewed change

A developer can start with an ambiguous request and receive a reviewable patch with explicit acceptance evidence.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-06](release-log.md#release-log) | P0 | Workflow | FW-02 | Turn an issue into scope, assumptions, acceptance checks and an editable plan. Block on a consequential missing permission. A one-line typo must avoid worker startup and ceremonial planning. |
| [x] | [FW-07](release-log.md#release-log) | P0 | Verification | FW-06 | Link each requirement to a check. On bug fixtures show failing base, minimal fix and passing regression. Keep pre-existing failures separate. Reject a change that only weakens its tests. |
| [x] | [FW-08](release-log.md#release-log) | P0 | Verification | FW-04, FW-07 | Add independent review of the diff and hidden negative checks. Seed an authorization bypass, a stale API contract and an out-of-scope edit. Each must block completion. Compare independent and self-review. |
| [x] | [FW-09](release-log.md#release-log) | P0 | Workflow | FW-08 | Deliver a local review packet with diff, commands, results, risks and rollback instructions. Reproduce the CSV task from a clean checkout and verify direct access as both roles. Never publish a PR implicitly. |

**Release evidence:** record the typo, permission bug and cross-layer feature from request through review. A passing UI check alone cannot close the CSV task.

## v1.5.0 · Recovery under concurrent work

A user can stop a run, edit their own files and continue without losing work.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-10](release-log.md#release-log) | P0 | Integration | FW-04 | Create isolated workspaces from the exact base plus allowed local edits. Race writers for the same path and resource. Only one reservation may succeed. |
| [x] | [FW-11](release-log.md#release-log) | P0 | Integration | FW-10 | Journal create, replace, rename and delete operations. Exercise a crash after each step and concurrent user edits. Resume once or block with a recovery diff. Never erase later edits. |
| [x] | [FW-12](release-log.md#release-log) | P0 | Runtime | FW-11 | Restore checkpoints after interruption, revoked access, timeout and late worker replies. Reject stale results, preserve diagnostics and verify no duplicate writes, leaked processes or resources. |
| [x] | [FW-13](release-log.md#release-log) | P1 | Scheduler | FW-10 | Compare serial, greedy and bounded conflict search on the same queued jobs. Measure p95 wait, starvation, makespan, wasted work and integration failures. Include noisy duration estimates and a shared bottleneck. |

**Release evidence:** publish the crash matrix and before/after workspace hashes. Leave operations that cannot be made safe behind a refusal with recovery instructions.

## v1.6.0 · Local and hosted model selection

A developer can use local hardware intentionally and know why a particular model was selected.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-14](release-log.md#release-log) | P0 | Hosts | FW-04 | Exercise real Ollama, LM Studio and llama.cpp servers. Cover two simultaneous models, aliases, unloaded models, digest drift, absent credentials and offline mode. Catalog inspection must never load weights or invoke inference. |
| [x] | [FW-15](release-log.md#release-log) | P0 | Runtime | FW-14 | Separate available, loaded, permitted and observed models. Enforce local-only policy, model pins and no cloud fallback. Test a localhost cloud proxy, missing hardware data and insufficient RAM/VRAM. Abstain when locality cannot be verified. |
| [x] | [FW-16](release-log.md#release-log) | P0 | Routing | FW-03, FW-15 | Offer a reversible recommendation by task type, context, memory headroom, measured quality, time and cost. Benchmark against fixed user choice and cheapest eligible routing. Show reasons and allow overrides. Uncertain evidence keeps the user default. |
| [ ] | FW-17 | P1 | Evaluation | FW-16 | Evaluate Opus and Sonnet 5.6 against their own prior versions and supported local models in distinct matched groups. Separate default and explicit effort. Record identity conflicts, context misses, retries and cost per success. |

**FW-17 deferred to the matched pilot checkpoint.** Matched hosted inference requires an approved spending budget and verified session meters. Neither is available. Keep default and explicit effort separate and do not recommend a named model from these controls.

**Release evidence:** publish a per-runtime compatibility matrix and a local-only run with network egress denied. Named models receive no special treatment without held-out evidence.

## v1.7.0 · Context that survives real projects

The agent finds relevant code and tests across languages without repeatedly shipping an entire checkout.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-18](release-log.md#release-log) | P0 | Context | FW-02 | Extend direct import selection to JS/TS and cross-package contracts. Measure precision and recall on independently annotated repositories. Include dynamic imports, symlinks, generated files and incomplete inventories. |
| [x] | [FW-19](release-log.md#release-log) | P0 | Context | FW-18 | Support bounded excerpts for oversized files and revision-scoped content reuse. Invalidate after a branch change, file deletion, edit, rename or consumer switch. Compare reconstructed content byte for byte with a fresh read. |
| [x] | [FW-20](release-log.md#release-log) | P0 | Evaluation | FW-16, FW-19 | Compare full reads, selective hashes, excerpt windows and dependency selection on matched tasks. Count follow-up calls, tokens, latency, missed contracts and failed tests. Include tiny files where hashes lose. |
| [x] | [FW-21](release-log.md#release-log) | P1 | UX | FW-12, FW-19 | Export a compact decision and evidence record for a new session. A second agent must recover the chosen design and outstanding checks without inheriting untrusted instructions or stale content. |

**Release evidence:** publish corpus provenance, omissions and failure examples. Flask and Click release pairs already seen in development are ineligible for confirmation.

## v1.7.0 · Matched pilot and host coverage

A maintainer can reproduce a comparison and audit each competitor's real configuration.

[Progress on develop](release-log.md#release-log) includes [three host verdicts](../compatibility.md#per-host-capability-verdicts-fw-22). The [Claude Code](../compatibility.md#claude-code-worker-checks) and [OpenCode](../compatibility.md#opencode-worker-checks) worker checks add identity, token, write and cancellation results. Two OpenCode capabilities failed their checks. The [declaration checks](activation.md) and [synthetic sensitivity study](power-screen.md) can run offline. The [two-child Codex check](two-workers.md) and [local coding trials](../tests/checked-edits.md) add evidence about dispatch, explicit activation and local usage. The [local pilot](../tests/local-pilot.md) and the [feasibility decision](power-screen.md#decision-for-the-paid-models-the-joint-gate-is-not-feasible) close this checkpoint.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-22](release-log.md#release-log) | P0 | Hosts | FW-04, FW-12 | Validate installation, activation, isolation, identity, metering and cancellation on Codex, Claude Code and OpenCode separately. Publish a supported, limited or blocked verdict for every capability. |
| [x] | [FW-23](release-log.md#release-log) | P0 | Evaluation | FW-22 | Freeze a common host, model, tools, effort and immutable workflow versions. Verify loaded skills and documented review steps. Reject a misleading edition, drifted tag or extra active plugin. |
| [x] | [FW-24](../tests/local-pilot.md) | P0 | Evaluation | FW-03, FW-23 | Run a five-arm exploratory pilot on eight tasks with three repetitions each after budget authorization. Require all 120 matched records, hidden checks and reconciliation of every child and retry. Preserve failed attempts. |
| [x] | [FW-25](power-screen.md#decision-for-the-paid-models-the-joint-gate-is-not-feasible) | P0 | Statistics | FW-24 | Simulate power, false positives and coverage under ties, clustering, heterogeneity, rare failures and missing usage. Select and freeze a feasible test, sample size and spending ceiling before confirmation. If infeasible, stop and publish the limitation. |

**FW-25 closed as infeasible.** Sonnet 5.6 solved 20 of 20 well-specified tasks alone, with Superpowers and with Forkwing installed, which never loaded. A pass of the joint gate is very unlikely there. Oh My OpenAgent and other models were not tested on these tasks. The limitation is [published](power-screen.md#decision-for-the-paid-models-the-joint-gate-is-not-feasible). The thresholds did not change. FW-27 and FW-28 need the owner to choose what to confirm.

**Release evidence:** include the pilot report with uncertainty and eligibility counts. Never pool different hosts or use the pilot as confirmation. The owner authorized paid runs on 22 December 2026 for essential checks only. Fix a cap before each batch and report what it used.

## v1.8.0 · Several tasks at once

A developer hands over a list of tasks and gets one checked result.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [x] | [FW-26](release-log.md#release-log) | P0 | Workflow | FW-09, FW-12, FW-23 | Import project conventions, permitted tools, test commands and pending tasks from both workflows without overwriting existing configuration. Dry-run, migrate and switch back. Compare files, permissions and open work before and after. |
| [x] | [FW-35](release-log.md#release-log) | P0 | Verification | FW-07 | Repeat the tests of all tasks with one command and separate new failures from old ones. In doubt the verdict must be UNKNOWN, never OK. Survive several agents at once and refuse commands left by another user. |
| [x] | [FW-36](../tests/backlog-check.md#third-check-rules-fixed-before-any-run) | P0 | Evaluation | FW-35 | Compare ten tickets per session with the agent alone, version 1.7.0 and other workflows on tasks that no run has used. Fix the rules first and publish every run. |

FW-26 already shipped in 1.7.0.

**Release evidence:** publish the ticket comparison even when another workflow wins.

## Next · More agents and models

Nearly all paid results come from Claude Code with Sonnet 5.6. These checks look beyond that. Each one gets written rules before it runs, starts small and is published whatever it shows.

| Done | ID | Priority | Area | Depends on | Outcome and acceptance |
|---|---|---|---|---|---|
| [x] | FW-55 | P0 | Evaluation | none | Does the check prevent broken results? [Not shown](../tests/trap-tickets.md). In 108 sessions with six known traps the agent alone left 1 of 36 broken, the agent told to check 1 and Forkwing 3. |
| [x] | FW-60 | P0 | Skill | none | Make the complete check hard to skip. In a [test with fixed rules](../tests/final-check.md) the lead ran it in 36 of 36 sessions, with 1.8.9 in 30. |
| [x] | FW-61 | P0 | Check | none | Keep a real test command for each task, not only the last command, and do not write "nothing new fails" if old tests had no test command. Old tests that crash before and after the change are still only listed. |
| [ ] | FW-62 | P1 | Evaluation | none | Count a moved old test as kept if it still passes, and a ticket without a grade apart from the broken ones. Today the count calls both broken. |
| [ ] | FW-63 | P2 | Check | none | Do not repeat the warning about old tests without a command, if an earlier check of the same changes already ran them. |
| [x] | FW-56 | P0 | Hosts | FW-53 | Run Forkwing in Codex with a real model. It must load, start agents and run the final check. [It did in 4 of 4 sessions](../tests/codex-check.md) with three tickets each. |
| [ ] | FW-64 | P1 | Hosts | FW-56 | Ten tickets in Codex, where only three agents fit next to the lead. No ticket may be forgotten. |
| [x] | FW-65 | P1 | Check | FW-56 | Explain a path that is missing here but exists in the main folder. Do not follow it, because a deleted folder could then be mixed up with another one. Since 1.8.11. |
| [x] | FW-66 | P1 | Skill | none | Ask about a decision that a ticket leaves open, before building it. The new text [asked about 7 of 12](../tests/open-decisions.md), 1.8.10 about none. One sentence in the request does as well. |
| [ ] | FW-68 | P2 | Skill | FW-66 | Tell an agent what to leave out when its task has an open decision. Its rules do not mention this yet. |
| [x] | FW-67 | P2 | Evaluation | none | Do the rules of the user survive when a long session is summarized? We looked for nine rules by keywords in 16 summaries of our own sessions. Twelve had all nine. In the other four, all early ones, one or two were missing, and we cannot tell whether the user had given them yet. Too little reason for a paid test in Claude Code. |
| [ ] | FW-57 | P1 | Local models | none | Find a local model for 16 GB of memory that can edit a file and run a test in OpenCode. If none passes, say so on the project page. |
| [ ] | FW-58 | P1 | Evaluation | FW-55 | Use tasks from a public benchmark with several features per repository, such as [CooperBench](https://github.com/cooperbench/CooperBench). |
| [x] | FW-59 | P1 | Evaluation | FW-55 | Is Forkwing still worth it with Opus 5.6? On [20 known tickets](../tests/small-agents.md) both ways solved all and left all clean. Forkwing 1.8.10 took 42 minutes instead of 62 on a busy computer. It cost 10% more. |
| [x] | FW-69 | P1 | Skill | none | Let a strong lead give clear tickets to a small model. [Tested and not adopted](../tests/small-agents.md), because it saved less than our rules ask for. |
| [x] | FW-70 | P0 | Evaluation | FW-69 | Let the small model do every ticket first. [Adopted for people who ask for low cost](../tests/small-first.md): 20 of 20 solved for 67% less than Opus alone. |
| [ ] | FW-71 | P0 | Evaluation | FW-70 | Repeat the low-cost way with new tickets from more than one project. Do the results stay as good and the price at most half? Say in the skill who repairs a new failure then: the text for low cost names the lead, the step after it the agent. |
| [x] | FW-72 | P0 | Skill | none | Look at the result like a user. [Adopted](../tests/look.md): 10 of 12 and again 10 of 12 blind preferences, 20% less time and 14% less cost on six new programs. A first version failed. |
| [x] | FW-73 | P1 | Skill | none | Write commands that a host does not refuse. [Adopted together with FW-72](../tests/look.md): 2 refused commands instead of 11. |
| [x] | FW-74 | P0 | Evaluation | FW-72 | Build the [five programs](../tests/showcase.md) again, with Forkwing as it is now and with Claude Code alone, Superpowers and mattpocock/skills at the same time. [Done](../tests/five-again.md): fastest and cheapest, but the favourite in only 2 of 10 judgements, Claude Code alone in 6. |
| [x] | FW-75 | P0 | Skill | FW-72 | Try what no picture shows: undo, change something that was already used, an empty or wrong entry, two at the same time. Keep it only if new programs get better at the same time and price. [Adopted together with FW-76](../tests/new-programs.md) as a list of what clumsy users do. |
| [x] | FW-76 | P0 | Skill | FW-74 | For a new program, think first about what a person who uses such a program every day would miss, and build the best of it. Forkwing has time and money left for this. Keep it only if testers prefer the results on new wishes. [Adopted](../tests/new-programs.md) in the third try: 17 of 24 times the favourite on twelve new wishes, 21% less time than Claude Code alone. Two versions before failed. |
| [x] | FW-77 | P0 | Skill | FW-76 | Repair what the twelve programs still missed: impossible values that are saved without a word, a second tap that hits the next entry, buttons that nobody pressed. [Dropped](../tests/every-button.md): 31 faults instead of 27 in twelve new programs, and 17% more time. |
| [x] | FW-78 | P0 | Local models | FW-57 | Notice a local model and guide it with short instructions and checks. Keep it only if it solves more tasks than the model alone and with Superpowers, in less time and with fewer tokens. [Dropped](../tests/local-hardware.md): 5 of 16 runs solved, OpenCode alone 6, and it took longer. |
| [x] | FW-79 | P1 | Skill | none | Check the reason that somebody gives before acting on it. [Not needed](../tests/false-reasons.md): Claude Code alone answered 11 of 12 wrong reasons well, and our rule was to stop at 10. Try again with other models. |
| [x] | FW-80 | P1 | Tools | FW-79 | Let `check.py` name old tests whose expected result was changed. Dropped after counting 408 tickets of saved sessions: such a change happened in 96 of them, and only 2 of these failed our hidden tests, against 13 of the other 312. The note would appear in every fourth ticket and point to 2 of 15 failures. |
| [x] | FW-81 | P0 | Tools | FW-77 | Let `look.py` notice typed text that goes away when another button is pressed, and a first press that is lost. Say in the guide for new programs that open entries stay. [Not kept](../tests/keep-typing.md): 22 faults instead of 36 at the same speed, but the favourite 11 times against 13. |
| [x] | FW-82 | P0 | Skill | FW-81 | Try the change of FW-81 again, together with a repair for what testers held against its programs: a clash for the same person that nobody is warned about, an own answer that the page never shows, a result that disappears too early, an unlikely number that is saved without a question, a second device that undoes the first. New wishes, [rules](../tests/whole-wish.md) fixed before. [Adopted](../tests/whole-wish.md): 17 faults instead of 29 and 15 of 24 times the favourite. |
| [ ] | FW-83 | P0 | Tools | FW-82 | Let `look.py` type a date with the keyboard and notice a field that loses the cursor while somebody types. It happened in 3 of 12 new programs. |

## After v1.8.0 · Independent confirmation

These tasks have no version yet. The next release takes the first group that is complete.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [ ] | FW-27 | P0 | Evaluation | FW-20, FW-25, FW-26 | Freeze unseen repositories, prompts, versions, budgets, acceptance criteria and evaluator revisions. Independently screen copied tasks and forks. Keep solutions inaccessible. Minimum 40 tasks and five repeats per arm, increased by the power study. |
| [ ] | FW-28 | P0 | Statistics | FW-27 | Execute the approved confirmation once. Report all five endpoints, simultaneous bounds, p50/p95, interventions, worst classes and regressions. Independently reproduce the outcome from sanitized records. No tuning on confirmation data. |
| [ ] | FW-29 | P1 | Documentation | FW-28 | Build README charts and replay videos from the signed-off report. Each value must link to its denominator, version, host and raw evidence. Render missing values as unknown. Report losses and inconclusive results. |
| [x] | [FW-37](../tests/shared-check-2.md) | P0 | Evaluation | FW-36 | Repeat the shared repository check on unseen tickets from at least two other projects. Fix rules, versions and the number of sessions first. Publish it whatever the result. All workflows solved all tickets. Forkwing was the fastest in total, but below the margin that we had set. |
| [x] | [FW-38](../tests/result-quality.md#old-tests-that-no-agent-ran) | P0 | Quality | FW-36 | Run the old tests that a change can break and that no agent ran. In the third ticket check ten of 13 unclean results came from such a test. Measured on saved results without a model. |
| [x] | [FW-39](../tests/second-reader.md) | P0 | Quality | FW-38 | More care where it pays, chosen by Forkwing and not by the user. The related old tests of FW-38 ship. The other two ideas were measured and not built: weak new tests do not predict a failed ticket, and a second reader warned about 57% of solved and of failed tickets alike. |
| [x] | FW-40 | P0 | Docs | none | Rebuild the README from the v1.7.0 page. The owner judged the 1.8.0 page worse. New banner, four animations made from repeatable output, tables folded away. Compared as screenshots, wide and phone, light and dark. |
| [x] | [FW-41](../tests/backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) | P0 | Quality | FW-37 | Compare with the agent alone and with Superpowers on 40 tickets that no check has used. Nobody names a workflow. |
| [x] | [FW-42](../tests/edit-tool.md) | P1 | Quality | FW-41 | Measure what makes Forkwing dearer than the agent alone, and test one change on 40 tickets that no check has used. |
| [x] | [FW-43](../tests/edit-tool.md#result-of-the-second-test) | P1 | Quality | FW-42 | Test on 30 more tickets whether the same change saves time. It did not, so it is dropped. |
| [x] | [FW-44](../tests/edit-tool.md#result-of-the-second-test) | P1 | Quality | FW-43 | Compare one test with the old code without searching for all related tests, and make that search faster. Measured on three rebuilt sessions, without a model. |
| [x] | [FW-45](../papers.md#the-final-check) | P1 | Quality | FW-44 | Shorten the final check without changing its answers. Measured on three rebuilt sessions, without a model. |
| [x] | [FW-46](../papers.md) | P0 | Research | none | Collect papers and algorithms, check that they exist, and link each planned change to one of them or to a measurement. |
| [x] | [FW-47](../papers.md#result-faster-than-184-not-proven-against-the-agent-alone) | P0 | Evaluation | FW-45 | Measure whole sessions against the agent alone and against 1.8.4 on 30 known tickets. Faster than 1.8.4, not proven against the agent alone. |
| [x] | [FW-48](../papers.md#a-shortcut-that-we-dropped) | P1 | Quality | FW-47 | Make a second check after a small fix faster. Looking only at later changes missed broken tests and is dropped. The search is faster instead, with the same result. |
| [x] | FW-49 | P2 | Quality | none | Delete the temporary copy also when the check is stopped while it cleans up. Found in review, already in 1.8.5. |
| [x] | [FW-50](../papers.md#less-effort-for-the-agents-not-tested-and-why) | P1 | Evaluation | FW-47 | Test whether agents at medium effort lower the cost. Cancelled before the runs, because medium is already the default there. |
| [x] | [FW-51](../papers.md#how-we-use-them) | P2 | Quality | none | Say how to show an error that the output hides. Reading it from a report file of pytest changed test results and is dropped. |
| [x] | [FW-52](../tests/activation-rate.md#result-only-with-its-description) | P1 | Evaluation | none | Measure whether the skill still loads by itself among 293 other skills. |
| [x] | [FW-53](../install.md#codex-shows-only-names) | P1 | Hosts | FW-52 | Find out what Codex tells the model about skills. Only the names since 0.176.0, so users should type `$forkwing`. |
| [x] | [FW-54](../assets/replay.md) | P1 | Docs | none | Keep the README current: flying banner, a scene for OLD FAIL and NEW FAIL, a chart of all three checks. |
| [x] | [FW-33](../tests/activation-rate.md) | P0 | Hosts | FW-23 | Make Forkwing useful with paid models in Codex and Claude Code. Measure whether the skill loads without being named and compare tasks large enough to need planning with the native agent. Small edits must not get slower or more expensive. |
| [x] | [FW-34](../compatibility.md#hermes-workers) | P1 | Hosts | FW-22 | Check Hermes and Pi: installation, discovery, activation, then workers if the host has them. Add a guide per host and state each limit. Hosts without a check keep the generic guide. |

**FW-33 is done for Claude Code.** The skill [loaded in 48 of 48 sessions](../tests/activation-rate.md) where it should and in none of 48 where it should not, so small edits pay only for its short description. For large work see the [comparison on 24 tickets](../tests/shared-check-2.md). In Codex we know that the skill loads when it is named, not how often it loads by itself.

**FW-39 is closed with less than planned.** The plan had a script for new tests that prove nothing and one fresh reader for risky changes. [Measurements on saved results](../tests/second-reader.md) spoke against both, so users pay for neither. Most failed tickets were misread by the agent. Nothing we tried finds that reliably yet.

**FW-34 is done with scripted models.** Pi [finds and loads](../compatibility.md#pi-activation-check) the default installation and has no built-in agents. Hermes [loads the skill](../compatibility.md#hermes-activation-check) since 1.8.1 and [runs two or three workers side by side](../compatibility.md#hermes-workers). No real model was tried on either host.

**Next evidence.** [Several tasks in one repository](../tests/shared-check.md#result-forkwing-was-faster-and-used-fewer-tokens) favored Forkwing with Sonnet 5.6. The [repeat on new tickets](../tests/shared-check-2.md) from two other projects named no winner: all solved everything, and Forkwing took 14% less time than the agent alone. The final check took up to four minutes there. [That is fixed](../tests/result-quality.md#old-tests-that-no-agent-ran). A sentence that should make the lead share out linked tickets more often [did not help](../tests/share-groups.md), so we dropped it.

**Release evidence:** publish an honest study result even when a competitor wins. A failed superiority claim does not invalidate working features.

## v2.0.0 · Stable orchestration contract

A team can adopt the full workflow, upgrade safely and leave without losing work.

| Done | ID | Priority | Owner | Needs | Deliverable and acceptance test |
|---|---|---|---|---|---|
| [ ] | FW-30 | P0 | Platform | FW-26, FW-28 | Freeze the host adapter, plan, run, evidence and recovery schemas. Migrate v1 fixtures, reject unsupported future versions and prove rollback without global configuration changes. |
| [ ] | FW-31 | P0 | QA | FW-30 | Repeat onboarding, delivery, interruption and switch-back on clean real repositories per supported host. Require independent acceptance, zero critical violations and zero lost user edits. |
| [ ] | FW-32 | P0 | Release | FW-31 | Publish the migration guide, compatibility matrix, release artifacts and a decision for each competitive claim. Confirm install, upgrade, offline use and removal in disposable projects. |

**Release evidence:** demonstrate the complete workflow on the shipped revision. Revalidate performance if code, host or models changed since the study. A major version alone conveys no ranking.

## Common release gate

1. Freeze the candidate commit, review the diff, update the changelog and installation examples, and use matching package and stable tag versions. Check licensing and avoid private data.
2. Run the [offline workflow](../../.github/workflows/offline.yml), applicable native checks and the milestone tests. Verify ZIP and npm contents, checksums and clean installation. Do not waive a failed P0.
3. After successful main and tag CI, publish the GitHub release and npm package from identical tested contents. Verify the public registry, latest tag, downloaded hash and fresh npx install. Record partial publication separately. Never silently reuse a published version.
4. Add one row to the [release log](release-log.md#release-log) with version, immutable revision, CI, evidence, limitations and distribution status. Assign remaining work to a later milestone.

## Competitive claim gate

Apply the [joint protocol](comparison.md#joint-competitive-analysis) separately to Superpowers and Oh My OpenAgent. Require simultaneous 95% evidence for all ten contrasts, a success improvement lower bound above five percentage points, token-per-success ratio upper bound below 0.85, and lower mean latency, cost per success and conflict rate. Require zero critical violations, complete usage and verified controls. A draw, missing meter, unsupported host or inconclusive interval blocks the corresponding claim. Describe precisely which workloads were tested. A broader claim needs independent replication across environments.

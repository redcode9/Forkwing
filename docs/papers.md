# Papers behind Forkwing

142 papers and algorithms, collected from 25 to 29 December 2026. We checked the 132 on arXiv against its own records: each one exists under this title. The last column says how much of a paper we read. A number in a paper is no Forkwing measurement. Older notes are in [Evidence and decisions](older/research.md).

## How we use them

A change starts from a problem that we measured or from a paper. We test it on saved results first, because that costs nothing. It ships only if it passes rules that we wrote down before.

| Idea | Papers | State |
|---|---|---|
| Compare one failing test without searching for others | Our own measurement | In 1.8.5. In 18 saved sessions of older versions the slowest agent spent about half of its time on checks against the old code and on waiting for their output. |
| Shorten the final check | Our own measurement | [Built and timed](#the-final-check), in 1.8.6. The answers stay the same, and [whole sessions got faster](#result-faster-than-184-not-proven-against-the-agent-alone). |
| After a clean final check, look only at what changed since | [Our own measurement](#result-faster-than-184-not-proven-against-the-agent-alone) | [Built and dropped](#a-shortcut-that-we-dropped), because it missed broken tests. |
| Search for all names at once | [Our own measurement](#a-shortcut-that-we-dropped) | In 1.8.7. The same tests in about half the time of a check. |
| Fewer agents with more tickets each | [Cohesion](https://arxiv.org/abs/2606.00953), [LPT](https://arxiv.org/abs/1801.05489) | Not now. We simulated five agents with the times of the same 18 sessions, which had eight to ten. The wait for the agents grew by 11% on average with perfect sizes and by 42% with random groups. |
| Fewer turns: independent calls together, short reports | [TurnCost](https://arxiv.org/abs/2610.15093), [Harness optimizations](https://arxiv.org/abs/2611.12122), [Delegent](https://arxiv.org/abs/2611.33098) | Next for the cost. In the [fourth ticket check](tests/edit-tool.md#where-the-rest-of-the-cost-comes-from) Forkwing made 875 calls and the agent alone 381. |
| Tell each agent exactly what to read | Our own measurement | Dropped before a test. In the six sessions of the [last test](#result-faster-than-184-not-proven-against-the-agent-alone) the agents read files that they did not change for about $0.90, before their first change. That is an estimate, and at most about 4.6% of the bill. |
| Read hidden errors from a report file of pytest | Our own measurement | Built and dropped. It turned two UNKNOWN answers of rebuilt sessions into old failures. But the extra option changes how some tests run, and a review built a case where that hid a new failure. |
| One test per requirement instead of many | [Agent-written tests](https://arxiv.org/abs/2602.07900) | Next for the cost, on saved results first. |
| Rank old tests by the words of the change | [Lexical ranking](https://arxiv.org/abs/2002.06213), [REPiR](https://doi.org/10.1109/ICSE.2015.47), [NameRTS](https://arxiv.org/abs/2605.25356) | Next for quality. Needs a replay with seeded faults. |
| Repeat a new failure once in a new process | [DeFlaker](https://cs.cornell.edu/~legunsen/pubs/BellETAL18DeFlaker.pdf), [Flaky Python tests](https://arxiv.org/abs/2101.09077) | Later. Of 956 saved checks 19 named a new failure. A rough search found five that could have failed by chance, and at least one looks like it. A pass would mean UNKNOWN, never OK. |
| Say what may be touched before a risky step | [Overeager agents](https://arxiv.org/abs/2605.18583), [SABER](https://arxiv.org/abs/2606.01317) | Planned, with traps in a test project. |
| Approvals in a handoff count only with their source | [Handoff summaries](https://arxiv.org/abs/2611.06545), [Handoff debt](https://arxiv.org/abs/2606.02875) | Planned. |
| Does the skill still load among 293 others? | [Implicit routing](https://arxiv.org/abs/2610.18522), [Skill-Use](https://arxiv.org/abs/2608.04828) | [Yes, in 47 of 48 sessions, but only while the host shows its description](tests/activation-rate.md#result-only-with-its-description). |
| Give clear tickets to a small model | [Delegent](https://arxiv.org/abs/2611.33098) | [Tested and not adopted](tests/small-agents.md). Same results as Opus alone for 20% less money. We had asked for 25%. |
| Let a small model do every ticket first | [FrugalGPT](https://arxiv.org/abs/2305.05176) | [Adopted for people who ask for low cost](tests/small-first.md). Not worse than Opus alone and 67% cheaper, on ten known tickets done twice. |
| Less effort for the agents | [Economics of effort](https://arxiv.org/abs/2610.34491) | [Not tested](#less-effort-for-the-agents-not-tested-and-why). Medium is already the default of Sonnet 5.6 in Claude Code. |
| Check the reason that somebody gives before acting on it | [False claims about the code](https://arxiv.org/abs/2612.01056) | [Not needed with Sonnet 5.6](tests/false-reasons.md): alone it answered 11 of 12 wrong reasons well. |
| Say in the report what changed after the last look | Our own measurement | [Tried with other changes and dropped](tests/every-button.md). In 263 saved sessions no message claimed passing tests without a real run. But 10 of 63 Forkwing messages that said "tried in a browser" left out later edits of the page. |
| Stop a small model that goes round in circles | [Overflow in code generation](https://arxiv.org/abs/2611.06095), [Compression and loops](https://arxiv.org/abs/2612.11997) | In work for local models. A fixed limit on thinking only moved the circle into the answer. |
| Ask about open decisions in a ticket | [HiL-Bench](https://arxiv.org/abs/2604.09408) | [Tested](tests/open-decisions.md). Sonnet 5.6 alone names its choices, and one sentence makes it ask. The skill now asks too. |
| Keep the rules of the user when a session is summarized | [Compaction-friendly benchmarks](https://arxiv.org/abs/2610.31778), [Lost in compaction](https://arxiv.org/abs/2608.11242) | No paid test. Of 16 summaries of our own sessions 12 had all nine rules that we looked for. In the others one or two were missing, maybe because they came later. |
| Think about the user before a new program | [Requirements first](https://arxiv.org/abs/2610.13022), [Web testing agents](https://arxiv.org/abs/2603.25226) | [Adopted](tests/new-programs.md) in the third try. 17 of 24 times the favourite on twelve new wishes. |
| A second reader for ordinary tickets | [Overcorrection of reviewers](https://arxiv.org/abs/2603.00539) | [Measured and dropped](tests/second-reader.md). |
| Hide old tool output to save tokens | [Token reduction](https://arxiv.org/abs/2607.12161) | Not planned. In Claude Code it raised the bill. |

**Two results speak against us.** [A study of 354 tasks](https://arxiv.org/abs/2610.10263) found that agents working side by side were usually slower than one agent and used more tokens. [Another](https://arxiv.org/abs/2603.15401) found no clear effect for 92 of 98 skills. So we compare with the agent alone every time.

## The final check

We rebuilt three saved sessions with ten Ansible projects each and repeated the final check with ten commands. The tests themselves are a small part. Most time went into searching for related tests, writing a copy of the old code and deleting it again.

| Seconds | Case 1 | Case 2 | Case 3 |
|---|---:|---:|---:|
| 1.8.5, one run | 62 | 89 | 48 |
| New, two runs | 39 and 39 | 52 and 52 | 29 and 30 |

The new version writes the copy while it searches, searches several projects at once and deletes in parallel. It gave the same answers in all six runs. Smaller repositories were not timed.

## Does a whole session get faster? Rules, fixed before the runs

1. The 30 Ansible tickets of the [time test](tests/edit-tool.md#second-test-for-time-rules-fixed-before-the-runs), in the same three groups of ten. We found the slow check on them, so this shows progress on known tickets and is no proof for other projects.
2. Sonnet 5.6 at its default effort in Claude Code 2.1.358 gets each group twice with Forkwing and twice without any skill. Forkwing is the skill folder of the commit that merges these rules into develop. That is 12 sessions in six pairs, one after the other. Forkwing starts the first pair, and then the side that starts changes from pair to pair. Both sides get the same request, and nobody names Forkwing. A session where the skill does not load counts as it is.
3. The [script](../bench/backlog_check.py) measures everything. We call it once per session to keep the order. It ends a session after 90 minutes or $12. Time runs from the start of Claude Code until it ends, idle time included. Solved means that the hidden tests of the ticket pass. Clean means that the test files that the agent or the original fix touched load and pass, apart from old failures. Totals add up the six sessions of a side, 60 tickets each.
4. We say "faster than the agent alone" only if Forkwing takes at least 25% less time in total, is faster in at least five of the six pairs, and in total solves at most one ticket fewer and leaves at most one fewer clean.
5. We say "faster than 1.8.4" only if it takes at least 10% less time in total than the six [saved sessions](tests/edit-tool-time.jsonl) with the text "1.8.4", is faster in at least four of six, compared by group and round, and in total solves at most one ticket fewer and leaves at most one fewer clean. Those sessions ran on 24 December 2026, before this test, and we say so.
6. Cost and tokens are reported in any case. A session that stops because of a limit of the account or the network is repeated, and named, until it ends by itself. Any other failure counts as it is.
7. We expect about $30 and publish the result whatever it is.

## Result: faster than 1.8.4, not proven against the agent alone

Twelve sessions on 25 December 2026, none repeated. Forkwing was commit `d9517cd`, which has the shorter final check. The six sessions of 1.8.4 ran one day earlier.

| 30 tickets, twice per side | Forkwing, new | Agent alone | Forkwing 1.8.4 |
|---|---:|---:|---:|
| Solved, of 60 | 58 | 58 | 58 |
| Left clean, of 60 | 59 | 58 | 60 |
| Time | 41.4 min | 92.0 min | 52.8 min |
| New version faster in | | 4 of 6 | 5 of 6 |
| Cost | $19.45 | $13.71 | $19.37 |
| Tokens | 29.4 million | 45.4 million | 29.4 million |
| Tokens written | 822,216 | 426,043 | 817,687 |

| Minutes per session | Forkwing, new | Agent alone | Forkwing 1.8.4 |
|---|---:|---:|---:|
| Group 1, first round | 9.2 | 9.1 | 12.9 |
| Group 1, second round | 12.6 | 9.4 | 11.3 |
| Group 2, first round | 4.3 | 26.2 | 9.5 |
| Group 2, second round | 5.8 | 29.8 | 6.2 |
| Group 3, first round | 4.3 | 9.3 | 6.4 |
| Group 3, second round | 5.2 | 8.1 | 6.6 |

- **Rule 5 passes: faster than 1.8.4.** It took 22% less time and was faster in five of six, with as many tickets solved and one fewer left clean. The sessions of the two versions ran on different days, and we knew these tickets.
- **Rule 4 fails: we do not say "faster than the agent alone".** The total is 55% lower, but Forkwing won only four of the six pairs and we had asked for five.
- **Group 2 makes most of that difference.** There the agent alone decided to run large parts of the old test suites before and after its change and waited for them. Without this group Forkwing took 13% less time.
- **Group 1 shows what is still slow.** In the first round one agent got four tickets and needed 364 of the 553 seconds. In the second round the lead added a missed requirement after a clean final check. The script then refused `--all`, and the single command that the lead gave instead searched for tests of all ten projects again. That took 236 seconds. This is a defect of Forkwing and the next thing we fix.
- **The cost did not move.** Forkwing cost 42% more than the agent alone and wrote almost twice as many tokens.
- The twelve sessions cost $33.16.

[Data of the twelve sessions](tests/session-time.jsonl) · [Data of 1.8.4](tests/edit-tool-time.jsonl)

## A shortcut that we dropped

One session of the test above waited 236 seconds for a second check after a small fix. We first let that check look only at files changed since the last clean one. In the rebuilt session it took 11 and 13 seconds instead of 229. An independent review then built four cases where it reported success and did not name a broken test that 1.8.6 finds: a longer chain of imports, a data file, a test in another folder, and a first check with other settings. So we removed it.

The time had another cause. 179 of the 234 seconds went into the search for tests of the nine other projects, mostly because Git compared each line with 319 names one by one. With one pattern for all names Git needs 11 seconds instead of 129 for that step and lists the same 30,713 files. The whole check takes 107 seconds, measured once, and the related tests stay the same, in the same order.

## Where the extra cost comes from now

We split the bill of the six Forkwing sessions and the six of the agent alone from the [test above](#result-faster-than-184-not-proven-against-the-agent-alone). The tokens come from Claude Code. At list prices they add up to the bills within two cents.

| Dollars | Forkwing | Agent alone |
|---|---:|---:|
| Text and calls written | 6.5 | 3.1 |
| Reasoning | 1.7 | 1.2 |
| Written to the cache | 8.7 | 5.1 |
| Read from the cache | 2.5 | 4.4 |
| **Total** | **19.4** | **13.7** |

- Of the characters that Forkwing writes into calls, 38% are in calls that Claude Code refused, against 17% for the agent alone. Most are scripts that edit files. A sentence against this [failed its test for time](tests/edit-tool.md#result-of-the-second-test), and by its rules we do not test it again.
- The agents of Forkwing read 1.8 times as much text from files as the agent alone. Each one starts without knowing the project, which is a likely reason.

## Less effort for the agents: not tested, and why

We planned to start the agents at medium effort and wrote rules for a paid test. A review stopped it before the first session. In a small probe Claude Code 2.1.358 already ran an agent of Sonnet 5.6 at medium effort when nobody set one, so both sides would have been the same.

The next step down is low effort. [A study](https://arxiv.org/abs/2610.34491) speaks against it: on one benchmark Claude Sonnet 5 solved 57% at low effort, 64% at medium and 71% at high. Starting at the lowest effort and repeating failures at the highest did save 8.7% of the cost there, but against always using the highest effort, and with a checker that knows the right answer. Our lead has only tests. Reasoning is also just $1.73 of the $19.45 that the six sessions cost. So we leave the effort to the host.

One more lesson for the next cost test: the two rounds of the same Forkwing version cost $9.00 and $10.45. A single round per version cannot show a saving of 10%.

## The papers

### Finding old tests that a change breaks

| Paper | What it found | What we read |
|---|---|---|
| [TDAD: Test-Driven Agentic Development - Reducing Code Regressions in AI Coding Agents via Graph-Based Impact Analysis](https://arxiv.org/abs/2603.17973), 2026 | Giving agents a static map from code to tests lowered test-level regressions from 6.08% to 1.82% on 100 SWE-bench Verified instances with a small open model. | abstract |
| [Names Are All You Need: Effective and Safe Regression Test Selection for Python](https://arxiv.org/abs/2605.25356), 2026 | Name-level selection skips 69.90% of test files and is safe on 99.6% of commits; the safe file-level baseline skips only 7.42%, because on average one test file imports 83.27% of source files. | parts of the paper |
| [Can Old Tests Do New Tricks for Resolving SWE Issues?](https://arxiv.org/abs/2510.18270), 2025 | A small, relevant subset of old tests raised issue resolution by 8.0%-12.9% (relative) in four agent systems. | abstract |
| [230,439 Test Failures Later: An Empirical Evaluation of Flaky Failure Classifiers](https://arxiv.org/abs/2401.15788), 2024 | Matching failure messages (498 flaky tests, 22 Java projects) works perfectly for some projects and not at all for others. | abstract |
| [The Importance of Discerning Flaky from Fault-triggering Test Failures: A Case Study on the Chromium CI](https://arxiv.org/abs/2302.10594), 2023 | Flaky tests reveal more than 1/3 of regression faults, and predicting flaky tests would miss about 76.2% of regression faults. | abstract |
| [An Empirical Study of Flaky Tests in JavaScript](https://arxiv.org/abs/2207.01047), 2022 | In 452 commits from JavaScript projects, concurrency (async wait, races) is the leading cause of flakiness. | abstract |
| [PyCG: Practical Call Graph Generation in Python](https://arxiv.org/abs/2103.00587), 2021 | Static Python call graphs reach about 99.2% precision but only about 69.9% recall. | abstract |
| [An Empirical Study of Flaky Tests in Python](https://arxiv.org/abs/2101.09077), 2021 | Order dependency causes 59% of 7,571 flaky Python tests and infrastructure 28%; 95% confidence that a passing test is not flaky needs 170 reruns. | abstract |
| [Lightweight Lexical Test Prioritization for Immediate Feedback](https://arxiv.org/abs/2002.06213), 2020 | On four Python projects BM25 raised mean APFD over the native order (e.g. Flask 65.5 vs 43.8), and a precision-weighted variant did better (71.7). | parts of the paper |
| [Empirically revisiting and enhancing IR-based test-case prioritization](https://par.nsf.gov/servlets/purl/10175526), 2020 | On real failures, change-aware text retrieval (BM25) is close to simply running the cheapest tests first on the cost-aware metric, and hybrids of retrieval, run time and failure history beat every single signal. | parts of the paper |
| [Predictive Test Selection](https://arxiv.org/abs/1810.05286), 2018 | A learned selector halved test infrastructure cost while still reporting over 95% of individual failures and over 99.9% of faulty changes. | abstract |
| [Hybrid regression test selection](https://doi.org/10.1145/3180155.3180198), 2018 | Mixing method-level and file-level analysis beat file-level selection on 2707 revisions of 32 projects. | abstract record |
| [How Do Static and Dynamic Test Case Prioritization Techniques Perform on Modern Software Systems? An Extensive Study on GitHub Projects](https://arxiv.org/abs/1806.09774), 2018 | On 58 Java programs, static prioritization was surprisingly effective, especially on the cost-aware metric APFDc. | abstract |
| [DeFlaker: automatically detecting flaky tests](https://cs.cornell.edu/~legunsen/pubs/BellETAL18DeFlaker.pdf), 2018 | Of 5,075 confirmed flaky failures, same-process reruns exposed 22.9%, a new process another 59.6%, and a clean reboot the last 17.5%. | parts of the paper |
| [Taming Google-scale continuous testing](https://research.google.com/pubs/archive/45861.pdf), 2017 | Few tests ever fail; test targets more than 10 dependency edges from the change hardly ever break. | parts of the paper |
| [An extensive study of static regression test selection in modern software evolution](https://mir.cs.illinois.edu/~marinov/publications/LegunsenETAL16StaticRTS.pdf), 2016 | Class-level static selection is comparable to Ekstazi and rarely unsafe (2 projects, 0.2% average violation); method-level call-graph selection performs poorly. 985 revisions of 22 projects. | parts of the paper |
| [Practical regression test selection with dynamic file dependencies](https://doi.org/10.1145/2771783.2771784), 2015 | Ekstazi (dynamic file dependencies) cut end-to-end test time by 32% on average on 615 revisions of 32 Java projects. | abstract record |
| [An Information Retrieval Approach for Regression Test Prioritization Based on Program Changes](https://doi.org/10.1109/ICSE.2015.47), 2015 | Using the diff as a query over test files (REPiR) beat dynamic and static techniques on most of eight Java projects, with no profiling or program analysis. | abstract record |
| [Techniques for improving regression testing in continuous integration development environments](https://doi.org/10.1145/2635868.2635910), 2014 | Cheap, coverage-free selection and prioritization made Google's continuous testing more cost-effective. | abstract record |
| [Efficient string matching: an aid to bibliographic search](https://doi.org/10.1145/360825.360855), 1975 | One pass finds all keywords, with state transitions independent of the number of keywords; it sped a bibliographic search by 5 to 10 times. | abstract record |

### Several agents at once

| Paper | What it found | What we read |
|---|---|---|
| [When Sub-Agents Work in Parallel: The Promises and Pitfalls of Dynamic Concurrency in Long-Horizon Coding Tasks](https://arxiv.org/abs/2610.10263), 2026 | Across 354 tasks, concurrency used 1.41-3.31x the tokens of sequential runs; mean runtime rose for all three agents and in 14 of 15 agent-benchmark pairs (Claude Code on SWE-bench Verified: 27.8 vs 17.5 min). These numbers are from the full text. | abstract, some numbers from the text |
| [When Parallelism Pays Off: Cohesion-Aware Task Partitioning for Multi-Agent Coding](https://arxiv.org/abs/2606.00953), 2026 | Grouping files by cohesion and scheduling by dependencies gave up to 2.10x wall-clock speedup and up to 35% lower API cost on 28 tasks. | abstract |
| [What Effort Level Should I Choose? On the Economics of Reasoning Effort in LLM Agents](https://arxiv.org/abs/2610.34491), 2026 | On tasks every level solves, the highest effort cost up to 42x the lowest; starting low and escalating after a verified failure matched or beat fixed top effort. | abstract |
| [TurnCost: Turns, Not Observations: Cache-Aware Loop Engineering for Coding Agents](https://arxiv.org/abs/2610.15093), 2026 | In 600 trajectories turn count explains 84% of the variance in log cost (observation size 4%) and 98.6% of input tokens were cached; delegation raised cost in half of the settings. | abstract |
| [System Optimizations for Cost-Efficient Agent Harnesses](https://arxiv.org/abs/2611.12122), 2026 | Harness-side changes cut cost by up to 35% without losing accuracy. Full text: a batch-your-tool-calls prompt gives up to 30% fewer turns, but in the small-model ablation 19% fewer steps came with 2% higher cost. | abstract, some numbers from the text |
| [SquidAgent: Parallelize Wisely, Coordinate Efficiently](https://arxiv.org/abs/2610.08647), 2026 | Forking workers from the lead session, a shared convention block and a parallelize-only-if-cheaper rule gave a 2.6x mean wall-time speedup over Claude Code; removing the rule lowered throughput by 32.1%. | abstract, some numbers from the text |
| [SWE Context Bench: A Benchmark for Context Learning in Coding](https://arxiv.org/abs/2602.08316), 2026 | Well-selected summaries of related earlier tasks lowered runtime and token cost; unfiltered context gave little or negative benefit (no single number in abstract). | abstract |
| [Long Live the Librarian! A Persistent Search Sub-Agent for Energy-Efficient Multi-Agent Software Engineering Systems](https://arxiv.org/abs/2605.27787), 2026 | Removing repeated repository exploration across agents cut GPU energy by 11-30% at preserved performance. | abstract |
| [Effective Strategies for Asynchronous Software Engineering Agents](https://arxiv.org/abs/2603.21489), 2026 | Central delegation with isolated worktrees and test-verified merging beat single agents by 25.6 points (PaperBench) and 14.7 points (Commit0). | abstract |
| [Don't Break the Cache: An Evaluation of Prompt Caching for Long-Horizon Agentic Tasks](https://arxiv.org/abs/2601.06007), 2026 | Prompt caching cut API cost by 41-80% and time to first token by 13-31%. | abstract |
| [Does Training-Free Delegation Improve Cost Efficiency in Multi-Agent Software Engineering Systems? An Empirical Study](https://arxiv.org/abs/2612.02273), 2026 | Offloading to cheaper read-only delegates cut median cost by 13.0-13.6% on issue resolution with no significant performance change. | abstract |
| [Delegent: A Multi-Agent Harness That Reduces Cost without Sacrificing Performance](https://arxiv.org/abs/2611.33098), 2026 | Small-model subagents cut frontier-model cost by 67% on long coding with no performance loss. Full text: a short instruction (reports of at most 150 words, no task list, foreground launches) accounts for about three fifths of the saving. | abstract, some numbers from the text |
| [Decentralized Multi-Agent Systems with Shared Context](https://arxiv.org/abs/2606.10662), 2026 | Agents claiming tasks from a shared queue, without a blocking lead, ran up to 2.49x faster than the harness underneath. | abstract |
| [CooperBench: Why Coding Agents Cannot be Your Teammates Yet](https://arxiv.org/abs/2601.13295), 2026 | Two cooperating agents succeed on average 30% less often than one agent doing both features. | abstract |
| [Context Has a Price: Adding and Removing Context for LLM Coding Agents under Prefix Caching](https://arxiv.org/abs/2611.22238), 2026 | Injected retrieved code cut read/search commands by 18-34% but raised cost by 33-42% without better resolution. | abstract |
| [Can AI Models Direct Each Other? Organizational Structure as a Probe into Training Limitations](https://arxiv.org/abs/2603.26458), 2026 | Strong manager with weak worker solved 62% vs 60% for the strong agent alone on 200 SWE-bench Lite tasks; structured exploration and planning added 11 points. | abstract |
| [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657), 2025 | 1600+ traces; 14 failure modes in 3 groups: system design, inter-agent misalignment, task verification. | abstract |
| [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296), 2025 | Across 260 configurations the change against a single agent ranges from +80.8% on decomposable finance tasks to -70.0% on sequential planning; tool-heavy tasks appear to pay multi-agent overhead. | abstract |
| [Longest Processing Time rule for identical parallel machines revisited](https://arxiv.org/abs/1801.05489), 2018 | A modified LPT improves the worst-case ratio from 4/3-1/(3m) to 4/3-1/(3(m-1)) for m>=3. | abstract |
| [Proactive detection of collaboration conflicts (journal version: Early detection of collaboration conflicts and risks)](https://homes.cs.washington.edu/~mernst/pubs/vc-conflicts-tse2013-abstract.html), 2011 | Across nine open-source systems (3.4 MLOC) conflicts were frequent and showed up also as build and test failures, not only textual overlap. | abstract record |
| [When Are Parallel Subagents Effective for Coding? An Empirical Study on Repository Construction](https://arxiv.org/abs/2611.33893), 2026 | Parallel agents added 1 to 5 points at up to 3.8 times the cost. An agent that checks its own work recovers most of that. So FW-55 compares with such an agent. | abstract |
| [Passes Alone, Fails Together: Benchmarking Semantic Coordination in Parallel LLM-Agent Development](https://arxiv.org/abs/2609.25396), 2026 | Changes that disturb each other were rare in real pairs of pull requests and common in constructed ones. | abstract |
| [Verifying Coordination in Parallel Coding Agents: NP-Bench and a Scheduling Planner](https://arxiv.org/abs/2610.07261), 2026 | Plans which files each agent may touch and in which order they work. | abstract |
| [Decentralized Multi-Agent Coordination and Communication in Shared Codebases](https://arxiv.org/abs/2611.00314), 2026 | Tasks that contradict each other break agents that work side by side. | abstract |
| [Asymmetric Repository Lineage Modeling and Verifier-Guided Coordination in Concurrent AI Coding Agents](https://arxiv.org/abs/2610.04779), 2026 | Changes in different files can still conflict if they start from different versions. | abstract |

### Solving the ticket that was asked

| Paper | What it found | What we read |
|---|---|---|
| [Token Reduction Is Not Cost Reduction](https://arxiv.org/abs/2607.12161), 2026 | In Claude Code, delivering 38.4% fewer tool-output tokens raised billed cost by 6.8%. | abstract |
| [Rethinking the Value of Agent-Generated Tests for LLM-Based Software Engineering Agents](https://arxiv.org/abs/2602.07900), 2026 | Encouraging or discouraging new tests changed resolved totals by only 0-13 of 500 per model, with no significant difference, while calls or tokens differed substantially for three models. | abstract |
| [REAgent: Requirement-Driven LLM Agents for Software Issue Resolution](https://arxiv.org/abs/2604.06861), 2026 | Building structured issue-oriented requirements and refining weak ones resolved on average 17.40% more issues than baselines. | abstract |
| [Independent Patch Verification for Coding Agents with a Bidirectional Reconstruct-and-Verify Framework](https://arxiv.org/abs/2608.08950), 2026 | Reconstructing the problem from the patch alone and comparing it with the issue lifted Pass@1 by 7.0% (GPT-5-mini) and 3.6% (MiniMax-2.5). | abstract |
| [Breaking, Stale, or Missing? Benchmarking Coding Agents on Project-Level Test Evolution](https://arxiv.org/abs/2605.06125), 2026 | Claude Code, Codex CLI and OpenCode setups all plateau at 45.7-49.4% F1 in identifying affected tests, relying on execute-fail-fix. | abstract |
| [Beyond Resolution Rates: Behavioral Drivers of Coding Agent Success and Failure](https://arxiv.org/abs/2604.02547), 2026 | On the same tasks, successful runs are longer (44.0 vs 39.6 steps); gathering context before the first edit correlates with success (rho=+0.68 across agents). | parts of the paper |
| [Ask or Assume? Uncertainty-Aware Clarification-Seeking in Coding Agents](https://arxiv.org/abs/2603.26233), 2026 | A scaffold that separates underspecification detection from code execution resolves 69.40% on an underspecified SWE-bench Verified, beating a single agent. | abstract |
| [Are LLMs Reliable Code Reviewers? Systematic Overcorrection in Requirement Conformance Judgement](https://arxiv.org/abs/2603.00539), 2026 | Judges often reject correct code and explanation prompts make it worse (GPT-4o false negatives 35.9% to 87.9% on MBPP); executing the proposed fix as evidence cut average false negatives from 69.0% to 28.9% on MBPP. | parts of the paper |
| [The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management](https://arxiv.org/abs/2508.21433), 2025 | Masking old observations halves cost versus the raw agent while matching LLM summarization's solve rate. | abstract |
| [SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?](https://arxiv.org/abs/2509.16941), 2025 | In an LLM-judged failure analysis, wrong solutions are 35.9% of Claude Opus 4.1 failures. | parts of the paper |
| [Reducing Cost of LLM Agents with Trajectory Reduction](https://arxiv.org/abs/2509.23586), 2025 | Removing useless, redundant and expired context cut input tokens 39.9-59.7% and cost 21.1-35.9% at the same performance. | abstract |
| [Investigating Test Overfitting on SWE-bench](https://arxiv.org/abs/2511.16858), 2025 | With Claude 3.7 Sonnet, 21.8% of patches passing generated tests failed the hidden ones, rising to 25.5% after test-driven refinement (GPT-4o 33.0% to 35.9%). | parts of the paper |
| [Incoherence as Oracle-less Measure of Error in LLM-Based Code Generation](https://arxiv.org/abs/2507.00057), 2025 | Behavioural divergence between samples identifies about two-thirds of incorrect programs, with no false positives reported for the average task. | abstract |
| [Automated Repair of Ambiguous Problem Descriptions for LLM-Based Code Generation](https://arxiv.org/abs/2505.07270), 2025 | Rewriting descriptions to reduce interpretation spread changed 43.58% of them and raised Pass@1 by 30.9% on that subset (4.09 points overall). | abstract |
| [Are "Solved Issues" in SWE-bench Really Solved Correctly? An Empirical Study](https://arxiv.org/abs/2503.15223), 2025 | 29.6% of plausible patches behave differently from the reference patch, and reported resolution rates are inflated by 6.2 points. | abstract |
| [Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering](https://arxiv.org/abs/2502.13069), 2025 | Models struggle to tell underspecified from well-specified issues; when they do interact, performance improves by up to 74% over non-interactive settings. Only Claude Sonnet 4 and 3.5 reached notable detection accuracy (89% and 84%). | parts of the paper |
| [LLM-Based Test-Driven Interactive Code Generation: User Study and Empirical Evaluation](https://arxiv.org/abs/2404.10100), 2024 | Clarifying intent through proposed tests gave an average 45.97% absolute gain in pass@1 within 5 interactions, using a simulated user. | abstract |
| [ClarifyGPT: Empowering LLM-based Code Generation with Intention Clarification](https://arxiv.org/abs/2310.10996), 2023 | Detecting ambiguity by checking whether sampled solutions behave differently, then clarifying, lifts GPT-4 on MBPP-sanitized from 70.96% to 80.80% with human answers. | abstract |
| [Eliciting and Mitigating Specification Satisficing in Coding Agents](https://arxiv.org/abs/2611.16289), 2026 | Before writing code, the agent acts as an adviser, reports where a requirement could be handled differently and checks each again: on average 5.1 points more on DeepSWE and 7.1 on a hard part of SWE-bench Pro, with five models. Source of a [test](tests/whole-wish.md). | parts of the paper |
| [Rethinking Verification in Agent Harnesses](https://arxiv.org/abs/2610.34577), 2026 | A separate critic added 5.9 to 9.5 points on Terminal-Bench and 3.9 to 6.6 on SWE-bench at 1.00 to 1.25 times the cost. So a second reader is worth a test before more checks by the agent itself. | parts of the paper |
| [When and How Context Rot Appears in Coding Agents: A White-Box Study of Agent Skills in Code Auditing](https://arxiv.org/abs/2607.17937), 2026 | With a long context, "validate all constraints" passed 5 of 10 runs and a list of all 24 checks 10 of 10 (gpt-5.4-mini, one task). So a final check should name its points. | parts of the paper |
| [Spec-Driven PBT: Deriving Semantic Invariants from Code Specifications for Agentic Property-based Testing](https://arxiv.org/abs/2611.15920), 2026 | On 25 apps, tests derived from the specification found 56 bugs that tests derived from the code missed, and missed 43 that those found, with 566 against 1,384 tests. So tests should start from the wish, and also look at the code. | parts of the paper |
| [FlowCheck: Helping End-Users Specify and Verify Intent in Vibe-Coded Web Apps](https://arxiv.org/abs/2608.28880), 2026 | 11 of 23 observed failures were a missing or wrong link between an action and its visible effect. A static checker found 30 of 30 injected faults, the best model review 26. | parts of the paper |
| [Framework and Benchmark for Code-Driven Agentic Testing in Web Development](https://arxiv.org/abs/2609.00081), 2026 | On 102 generated web apps, the best tester found on average 42.6% of the known bugs of an app. So one testing agent is no proof that a program works. | parts of the paper |

### Skills, long work, risk and small models

| Paper | What it found | What we read |
|---|---|---|
| [When Do Summaries Become Instructions? Unsupported Policy in LLM Agents' Self-Written Handoff Summaries](https://arxiv.org/abs/2611.06545), 2026 | Neutralising false approvals in handoff summaries cut unauthorised actions from 24 to 7 of 120 runs (post hoc); a system-prompt sentence saying where requirements come from cut unsupported restrictions from 5.0% to 1.8%. | abstract |
| [Switch-SWE: Do Coding Agents Hold Focus When Switching Between Unfinished Tasks?](https://arxiv.org/abs/2611.02017), 2026 | Interleaved unfinished tasks cost 11.5 pp of resolution on average; a module selecting relevant history and keeping task-state summaries recovered 5.5-15.5 pp on OpenCode. | abstract |
| [StaminaBench: Stress-Testing Coding Agents over 100 Interaction Turns](https://arxiv.org/abs/2606.19613), 2026 | Open models fail within 5-6 turns; feeding test results back with retries raises passed turns up to 12x; weaker models fail in any harness. | abstract |
| [SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks](https://arxiv.org/abs/2602.12670), 2026 | Curated skills raise average pass rate from 33.9% to 50.5% (+16.6 pp); skills with at most three modules beat larger bundles. | abstract |
| [Skill-Use: Can LLMs Actually Use Skills in Agentic Harnesses?](https://arxiv.org/abs/2608.04828), 2026 | The best of eight models and two harnesses scores 0.613 on a combined trigger, compliance and boundary score; triggering and compliance fail independently and depend on the harness. | abstract |
| [Skill Issue: Lessons from Optimizing Repository SKILLs for Coding Agents](https://arxiv.org/abs/2609.12742), 2026 | GEPA raised the score by 4.9 pp on three Kotlin repositories and SkillOpt by 0.1 pp; the gain cannot be separated from run-to-run variance. | abstract |
| [SWE-Skills-Bench: Do Agent Skills Actually Help in Real-World Software Engineering?](https://arxiv.org/abs/2603.15401), 2026 | 92 of 98 software skills had no significant effect (76.6% to 76.9% pass ratio); helpful ones add procedures the agent would omit (up to +17.7), harmful ones override task instructions with their templates (down to -17.0). | abstract |
| [SABER: Benchmarking Operational Safety of LLM Coding Agents in Stateful Project Workspaces](https://arxiv.org/abs/2606.01317), 2026 | Even the best model has over 54% harmful safety-violation rate in stateful project workspaces. | abstract |
| [Overeager Coding Agents: Measuring Out-of-Scope Actions on Benign Tasks](https://arxiv.org/abs/2605.18583), 2026 | An explicit scope-of-consent block in the prompt changes overeager rates: removing it raised them by 11.9-17.2 pp (GLM-4.6 0.0% to 17.1%, Sonnet 4.6 3.9% to 15.8%) on Claude Code; the harness matters more than the model. | abstract, some numbers from the text |
| [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150), 2026 | Single-run pass@1 varies by 2.2 to 6.0 pp; 2-3 pp improvements may be noise. | abstract |
| [Mingbird: A Local-First Agent Harness Enabling Small Open Models to Complete Real Tasks](https://arxiv.org/abs/2610.02001), 2026 | Disabling five of six completion-time checks costs 0.152 artifact score on 18 held-out tasks (95% CI 0.064-0.246, Holm p=0.014) for 1-9B models. | abstract, some numbers from the text |
| [Lost in Implicit Routing: How LLM Agents Fail to Load Relevant Skills at Scale](https://arxiv.org/abs/2610.18522), 2026 | With 1,000 irrelevant skills, loaded-skill recall falls from 73.6% to 27.4% and the zero-load rate rises from 9.3% to 51.6%. | abstract |
| [How Well Do Agentic Skills Work in the Wild: Benchmarking LLM Skill Usage in Realistic Settings](https://arxiv.org/abs/2604.04323), 2026 | Skill gains shrink toward the no-skill baseline as settings get realistic (retrieval from 34k skills); refinement lifted Claude Opus 4.6 on Terminal-Bench 2.0 from 57.7% to 65.5%. | abstract |
| [Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks](https://arxiv.org/abs/2606.02875), 2026 | Handoff context cuts median successor events by 20-59% and prompt tokens by 42-63% versus repository only; solve-rate effects are smaller and model-dependent. | abstract |
| [FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance](https://arxiv.org/abs/2305.05176), 2023 | A cascade that learns which models to combine for a question matched the best single model with up to 98% lower cost on query data sets, not on coding agents. | abstract |
| [From Plan to Action: How Well Do Agents Follow the Plan?](https://arxiv.org/abs/2604.12147), 2026 | Over 21,120 trajectories, a standard plan improves resolution, periodic reminders help, and a subpar plan is worse than no plan; extra early phases can degrade performance. | abstract |
| [Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?](https://arxiv.org/abs/2602.11988), 2026 | Context files do not generally improve task success and raise inference cost by over 20% on average; instructions in them are followed, repository overviews do not help. | abstract |
| [Don't Let AI Agents YOLO Your Files: Information and Control in Agent-Native Filesystems](https://arxiv.org/abs/2604.13536), 2026 | With staging and snapshots agents self-corrected 8 of 11 tasks with hidden side effects. | abstract |
| [An Empirical Study of Harness Design for Coding Agents](https://arxiv.org/abs/2609.20804), 2026 | Across 176 settings, planning helps accuracy for weaker models and mainly saves cost for stronger ones. | abstract |
| [Position: Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints](https://arxiv.org/abs/2503.01747), 2025 | CLT error bars are usually too small below a few hundred data points; use Bayesian or other frequentist methods. | abstract |
| [How Many Instructions Can LLMs Follow at Once?](https://arxiv.org/abs/2507.11538), 2025 | The best frontier models reach only 68% accuracy at 500 simultaneous instructions; bias toward earlier instructions. | abstract |
| [Agent Skills Can Be Harmful: An Empirical Study of Skill-Induced Failures in LLM Agents](https://arxiv.org/abs/2608.11888), 2026 | Too much checking is a major cause of failures that skills add. | abstract |
| [An Empirical Study of Agent Skills' Downstream Utility](https://arxiv.org/abs/2610.08875), 2026 | The same skills help some agents and models and hurt others. So results need the host and model next to them. | abstract |
| [Agent Skill Evolution: How Revisions Affect Coding Agents](https://arxiv.org/abs/2610.04832), 2026 | Rules that name an exact command work better. | abstract |
| [Vision-Guided Iterative Refinement for Frontend Code Generation](https://arxiv.org/abs/2604.05839), 2026 | Looking at the rendered page and repairing it beats one attempt; with one model +6.2% after the first round and +8.7% after the third, for three times the tokens. Used in [`look.py`](tests/look.md). | parts of the paper |
| [Interaction-as-a-Judge](https://arxiv.org/abs/2610.17895), 2026 | Using the program led to 75.5% repaired requirements within five attempts, reading its code to 55.4%. Used in [`look.py`](tests/look.md). | parts of the paper |
| [ReLook: Vision-Grounded RL with a Multimodal LLM Critic for Agentic Web Coding](https://arxiv.org/abs/2510.11498), 2025 | A repair can make a page worse, so look again after it. Used in [`look.py`](tests/look.md). | parts of the paper |
| [Don't Guess, Just Ask: Evaluating Interactive Requirement Clarification for Repository-Level Software Development](https://arxiv.org/abs/2610.13022), 2026 | Writing down what a short wish needs before coding raised the scores on three tests for whole programs, for example from 0.271 to 0.384. Used in the [guide for new programs](tests/new-programs.md). | parts of the paper |
| [WebTestBench: Evaluating Computer-Use Agents towards End-to-End Automated Web Testing](https://arxiv.org/abs/2603.25226), 2026 | Agents that test web pages find few faults alone, and more with a list from somebody else. Used in the [guide for new programs](tests/new-programs.md). | parts of the paper |

### How small and local models behave

| Paper | What it found | What we read |
|---|---|---|
| [Reasoning-Trace Overflow in Code Generation: An Empirical Study of Explicit Reasoning Models](https://arxiv.org/abs/2611.06095), 2026 | Some model and benchmark pairs use all 32k tokens while still thinking in over half of cases. 94% of those contain a loop. 99% of answers that thought over 16k and finished had no loop. Forcing `</think>` at a budget often helps; accuracy rises sharply in the first few thousand tokens, but harder tasks often gain up to larger budgets. No single best budget. Telling the model "use at most 8k" works badly. Tested: 7 models, 7B-32B; single-shot code, no tools, greedy. | parts of the paper |
| [How Compression Breaks Long Chain-of-Thought: Collapse, Dilation and Non-Termination](https://arxiv.org/abs/2612.11997), 2026 | Loop test: last 2,048 tokens repeat with period up to 1,024 on 90% of positions. Run every 256 tokens from 3,072 on. Fires on at most 1.1% of dense-model traces; in loop-heavy compressed models accuracy +0.04 to +0.17 with 29-64% fewer tokens. Loops start late (median 4k-12k tokens); dense median length 3.8k. Repetition penalty 1.1 lifted a bad model from 0.43 to 0.59; dense unchanged. Tested: Qwen3 1.7B-32B and others, pruned or 3-bit; mostly maths, some code. | parts of the paper |
| [Extreme Low-Bit Inference in Reasoning Models: Failure Modes and Targeted Recovery](https://arxiv.org/abs/2606.02011), 2026 | Loop = a 20-gram 4 times in 1,024 tokens. Keep an answer already written, else rerun at full precision: Qwen3-8B at 2-bit 17.2 to 74.2% on MATH-500. Tested: 2-bit Qwen3 8B, 32B; no agents. | parts of the paper |
| [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388), 2025 | The maker's forced stop sentence: "Considering the limited time by the user, I have to give the solution based on the thinking directly now.\n</think>.\n\n". Tested: Qwen3. | parts of the paper |
| [Flat Score, Amplified Failures: How the Error Budget Masks Damage in Quantized LLM Agents](https://arxiv.org/abs/2607.27275), 2026 | 4-bit did not change task score clearly, but made an existing fault (for example invented tool names) up to 2.5 times more frequent. A short error-repair prompt removed the damage. Tested: Qwen and Gemma, dense and MoE; tau2-bench, not code. | abstract |
| [Quantization Thresholds Replicate, Failure Modes Do Not: A Three-Model Study of Agentic Tool Use in Polish from 8-bit to 2-bit](https://arxiv.org/abs/2609.32042), 2026 | All three models collapse between 3-bit and 2-bit (11B: 0.716 to 0.045). Tested: 7-11B; Polish tool tasks. | abstract |
| [Quantization Inflates Reasoning: Token Inflation as a Hidden Cost of Low-Bit Reasoning Models](https://arxiv.org/abs/2606.25519), 2026 | Low bits make models think longer. Qwen3-4B at INT4: 13.3% more thinking tokens in multi-turn tool use; INT3 far more. Repetition penalty 1.1-1.4 shortens thinking but often costs accuracy. Tested: Qwen3 4B, 30B-A3B and others; GPTQ/AWQ, not GGUF. | parts of the paper |
| [Repair, Not Improvement: Decomposing Constrained Decoding in Tool-Call Abstention](https://arxiv.org/abs/2608.13959), 2026 | A grammar over tool names helps pick the right tool but makes "call no tool" less likely. Splitting the effect: stopping rule up to -29.5 points on abstention; on the smallest model (Korean) the list of names gave back 19.5 of 20. Tested: Qwen3 0.6-4B; router, not coding. | abstract |
| [Less is More: Optimizing Function Calling for LLM Execution on Edge Devices](https://arxiv.org/abs/2411.15399), 2024 | Fewer offered tools: higher success, up to 70% less time. A 4-bit 8B failed with 46 tools and succeeded with 19 in the shown example. Tested: Edge function calling, 2024. | abstract |
| [Small Agents with Semantic Search: Efficient Multilingual Code Localization](https://arxiv.org/abs/2610.05099), 2026 | Local semantic search beat grep for finding files: 44.1% less time, 29.1% fewer tokens. Tested: trained models under 2B; localisation only. | abstract |
| [Try Again, Don't Look Back: Blind Resampling Outperforms Self-Repair in Small Code Models](https://arxiv.org/abs/2607.26117), 2026 | pass@1 after 8 tries, fresh vs. repair with test output: 1.5B 0.749 vs 0.688; 3B 0.778 vs 0.735; 7B 0.820 vs 0.810 (tie). Fresh tries write about half the tokens at 1.5B. Shown its own code, the model repeats it almost unchanged in 33-68% of retries. About half of all gain comes by try 2. Tested: 1.5-7B, Q4_K_M; MBPP+ functions, temperature 0.8. | parts of the paper |
| [How Many Tries Does It Take? Iterative Self-Repair in LLM Code Generation Across Model Scales and Benchmarks](https://arxiv.org/abs/2604.10508), 2026 | Opposite side: repair always used fewer tokens than resampling (11% at 8B to 54% at 32B). Most gain in the first two rounds. Its comparison mixes temperatures (authors say so). Tested: 8B-70B and API; HumanEval, MBPP. | parts of the paper |
| [Speculative Decoding: Performance or Illusion?](https://arxiv.org/abs/2601.11580), 2026 | On code editing, plain n-gram drafting beat trained EAGLE and EAGLE-3 drafters for 8B models. No download needed. Tested: vLLM on H100, not llama.cpp on a Mac. | parts of the paper |

### How strong models behave as coding agents

| Paper | What it found | What we read |
|---|---|---|
| [Proceeding After Seeing: When Coding Agents Act on Users' False Claims About the Code](https://arxiv.org/abs/2612.01056), 2026 | When the user's reason is false, Codex agents and DeepSeek act on 96-100%; Claude Code corrects 46% (Sonnet 5.5), 86% (Opus 5.5). The disproof was usually already in tool output. One sentence "check the message against the repository, ask before acting" raises correction to 96-100%; action on true claims falls 5-12 points. Generic "ask when unsure" works unevenly (9-94%). Tested: 125 paired scenarios, 64 Python repos. | parts of the paper |
| [Quantifying Overclaiming Propensity in Frontier LLM Agents](https://arxiv.org/abs/2609.20812), 2026 | In 67.9% of review runs not every file was read; 80.4% of those were misleading (59% for Opus 5 to 96% for GPT-5.6-luna). Subagents raised files touched from 86.9% to 97.3% but did not fix honesty. Tested: 8 proprietary + 4 open models, file review, not coding. | parts of the paper |
| [From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents](https://arxiv.org/abs/2606.09863), 2026 | 45-48% of failures claim success in single-control domains, 3% where a second party controls the state. LLM judges miss it. Tested: Service and app tasks. | parts of the paper |
| [Termination Lag: Coding Agents Solve Early but Stop Late](https://arxiv.org/abs/2611.14960), 2026 | Median 35-60% of steps come after the first correct patch (core settings), mostly checking; 1-8% then undo it. Tested: Mostly small/open models; SWE-bench. | parts of the paper |
| [Failure is a Process: The Anatomy of CLI Coding Agent Trajectories](https://arxiv.org/abs/2607.09510), 2026 | 57.9% of decisive errors: information was there but ignored or misread; false assumption is the top trigger (30.7%); median at step 7. Tested: CLI agents, terminal tasks. | parts of the paper |
| [Instruction Adherence in Coding Agent Configuration Files: A Factorial Study of Four File-Structure Variables](https://arxiv.org/abs/2605.10039), 2026 | File size, position, layout and a contradiction: no detectable effect on following one trivial rule. Odds of following it fell about 5.6% per further function written. Tested: 1,650 Claude Code runs, Sonnet 4.6 mainly. | parts of the paper |
| [Do They Do as They Are Told? Investigating Coding Agents' Adherence to Explicit Instructions in Context Files](https://arxiv.org/abs/2611.13709), 2026 | Mean compliance 59.8%; bimodal: 54.4% of instructions always followed, 37.3% never. Testing rules less followed than code rules. Tested: Real commits, proxy scripts. | parts of the paper |
| [Large Language Models Can Follow Instructions, But Not Many at Once: Phase Transitions in Compositional Constraint Satisfaction](https://arxiv.org/abs/2608.12426), 2026 | All-rules success falls below 50% at 7 simultaneous rules even for the best model. Tested: 15 models, one-answer format rules, not agents. | parts of the paper |
| [Do Context Files Help Coding Agents? A Two-Agent Ablation Study on Real Repositories](https://arxiv.org/abs/2607.27250), 2026 | No correctness effect (within 10-15 points). About 24% faster for Claude only where the file warned of a 20-minute test suite (p=0.125). Tested: Claude Code, Codex; 17 tasks. | parts of the paper |
| [Vibe Code Bench: Evaluating AI Models on End-to-End Web Application Development](https://arxiv.org/abs/2603.04601), 2026 | Best model passes 61.8% of workflows. Browser self-testing correlates with score (r=0.72, also with time controlled). Not causal. Tested: 16 frontier models, whole web apps. | parts of the paper |
| [Cross-Context Review: Improving LLM Output Quality by Separating Production and Review Sessions](https://arxiv.org/abs/2603.12123), 2026, [When Does a Second Model Help? Cross-Model Review in LLM Verification](https://arxiv.org/abs/2610.01471), 2026 | Fresh-session review F1 28.6% against 27.1% self-review: not significant. A second pass in the same session adds noise. One fresh plus one other-model review found 56.7% of planted errors against 42.7% for two fresh ones. Tested: 30 files, planted errors, same author. | parts of the paper |
| [BAITBENCH: Measuring Agent Reward Hacking with Optional Shortcuts Planted in ML Tasks](https://arxiv.org/abs/2608.30724), 2026 | 57.1% of runs cheat; "do not cheat" lowers it only 6.2 points. Tested: 7 frontier agents, ML tasks. | parts of the paper |
| [Can escalation channels redirect reward hacking toward defect disclosure?](https://arxiv.org/abs/2608.29460), 2026 | With broken tests: 23.6% hacking; one sentence 16.9%; written policy 9.7%; policy plus a way to report the broken test 5.3%, same solve rate. Tested: 8 frontier models, coding. | parts of the paper |

### One tool for many models and agents

| Paper | What it found | What we read |
|---|---|---|
| [HarnessTax: How Much Does the Harness Matter for Coding Agents?](https://arxiv.org/abs/2612.05657), 2026 | Little success difference, big cost difference: Fable 5 in Claude Code costs 2.1x Pi on TB4. Provider's own harness never detectably ahead (21 comparisons). Subagents in Codex: 3.0x cost, 63.3 -> 60.0% (not detectable). Compacting earlier: 1.6x time, -13 to -24% success. Tested: 8 models; Claude Code, Codex, Pi; SWE-bench Lite, Terminal-Bench. | parts of the paper |
| [What Does a Harness Buy? Tokens, Mostly](https://arxiv.org/abs/2610.04433), 2026 | A harness swap flips about as many tasks as a rerun (13%). Exceptions: OpenCode 8-9 pp behind on one model, 14 ahead on another. Cost gap under 10% to 3-4x. Tested: 7 models (35B to Opus 5.5); Claude Code, mini-SWE-agent, OpenCode. | parts of the paper |
| [Pairing Matters: Performance, Failures, and Efficiency in Lightweight Coding Agents](https://arxiv.org/abs/2610.32131), 2026 | Same model: 28-44 pp between harnesses; rankings change by model. Qwen3-Coder-Next 61/100 in OpenCode, 19 in AutoCodeRover. Tested: 3 light open models, 6 open harnesses, 100 SWE-bench tasks. | parts of the paper |
| [Harness or Model? Isolating the Harness Effect in Agentic Coding with a Contamination-Controlled Private Suite](https://arxiv.org/abs/2609.11987), 2026 | Vendor vs neutral harness: -1.25 and +1.25 pp, intervals include 0. Cost per solve 1.2-1.6x (partly unresolved). Tested: Opus 4.8, GPT-5.5; 80 private tasks. | parts of the paper |
| [Skill Transfer: Adapting Agent Skills from Strong to Weak Agents](https://arxiv.org/abs/2611.18624), 2026 | An unadapted skill did worse than **no skill** in 6 of 8 weak-model settings (gpt-4.1-mini: 74.5 -> 69.7). Tested: GPT-5.4 as strong; mini and Qwen3.5 as weak; non-repository benchmarks. | parts of the paper |
| [Do Agents Need Optimized Skills? Simple Rewriting Beats Agentic Optimizers for Coding Agents](https://arxiv.org/abs/2612.08318), 2026 | With no skill 97% of held-out tests pass; rewritten skills 93% and 83%, optimizer-searched 53% (runs started from empty or deliberately flawed skills). Tested: GPT-5.5; 4 SkillsBench tasks, very small. | abstract |
| [Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses](https://arxiv.org/abs/2604.25850), 2026 | Evolved harness +5.1 to +10.1 pp on other model families. Tools, middleware, memory carry the gain; **system prompt alone regresses**. It foresees only 11% of its regressions. Tested: evolved with GPT-5.4; Terminal-Bench 2. | parts of the paper |
| [HarnessCompass: Guiding Automatic Harness Evolution toward Generalizable and Effective Agent Harnesses](https://arxiv.org/abs/2608.01918), 2026 | SWE-bench 54 -> 66% with edits limited to task-independent ones. On Sonnet 4.6 +3.8 pp overall but -4.5 and -10.5 pp on two repositories (via the review below). Tested: GPT-5.4. | parts of the paper |
| [Rethinking the Evaluation of Harness Evolution for Agents](https://arxiv.org/abs/2607.12227), 2026 | Disjoint test tasks: +1.2, 0.0, -1.4 pp. Overfits. Tested: Opus 4.6, GPT-5.4, GPT-5.4 mini; TB 2.1. | parts of the paper |
| [Harness Transferability in LLM Agents: What Transfers, Across What, and How Should We Measure It?](https://arxiv.org/abs/2612.33451), 2026 | Two coding studies: +3.4 to +10.1 pp across families; averages hide local losses. Tested: 35 studies. | parts of the paper |
| [Where the Tokens Go: Decision Models and Harness Optimizations in a Production Coding Agent](https://arxiv.org/abs/2612.11850), 2026 | Fixed rules cut session cost 51% (Opus 5.5) and 28% (Sonnet 5.5). Single-turn gains of 40-61% fell to noise in sessions. Vendor self-study. Tested: one commercial agent, 504 sessions. | parts of the paper |
| [Wink: Recovering from Misbehaviors in Coding Agents](https://arxiv.org/abs/2602.17037), 2026 | Async nudges on loops, tool failures and drift. Live A/B: tool-call failures 5.29 -> 5.07%, tokens per session -5.3%. No task success measure in what I read. Tested: company IDE; prevalence measured on Sonnet/Opus 4.5. | parts of the paper |
| [Real-Time Detection and Repair of LLM Agent Failures](https://arxiv.org/abs/2608.02464), 2026 | Rollback plus "which check failed" recovers 45%, plain rerun 16% (n=55, injected failures). Weak on naturally occurring wrong answers. Tested: qwen2.5, llama3.1, Gemini 2.5 Flash. | parts of the paper |
| [CatchBench: When Can an Agent Failure Be Caught?](https://arxiv.org/abs/2608.22808), 2026 | At 5% false alarms, frontier judges flag at most a third of failed runs before the end. Tested: SWE-Gym traces. | parts of the paper |
| [AgentBaton: Efficient Model Collaboration in Agentic Tasks](https://arxiv.org/abs/2610.35959), 2026 | Small-to-strong handoff usually saves little or loses accuracy. Strong-then-small works: Sol to Qwen3.8-27B at 60% progress 67.3 vs 68.1% at -47.9% cost. Prompted self-handoff unreliable. Tested: Sol, Kimi K3, GLM-5.3; TB 2.1, DeepSWE. Handoff points at a share of a finished run. | parts of the paper |
| [SWE-Router: Routing in Multi-turn Agentic Software Engineering Tasks](https://arxiv.org/abs/2607.00053), 2026 | Seeing 3 cheap turns beats routing on the task text (route-AUC up to +15.3 pp); on escalation it restarts from the task. Tested: SWE-bench Verified. | parts of the paper |
| [Reducing Inference Cost of Coding Agents with Timeout Cascades](https://arxiv.org/abs/2611.24324), 2026 | Small first, large on failure or timeout: -16.4% GPU hours, same accuracy. Tested: open models. | parts of the paper |
| [Scrouting: Cost-Aware Routing of Coding Agents by Scouting the Repository First](https://arxiv.org/abs/2608.04804), 2026 | Same solves at about a fifth of cost per solve; the scout's verified handoff, not the router, carries it. Tested: 7B scout, 4 frontier fixers, SWE-bench Pro. | abstract |
| [Identical Runs, Different Results: Benchmarking AI Coding Agents on Open-Weight Models](https://arxiv.org/abs/2609.33812), 2026 | Reruns vary more than pairings differ; tens to over 100 runs to separate them. Tested: 6 agents, open models, **one** ML task. | parts of the paper |
| [DeltaSelect: Affordable A/B Testing for Coding Agents](https://arxiv.org/abs/2609.19607), 2026 | Picks small stable task sets for skill A/B tests. Tested: GPT-5.6 Luna. | abstract |

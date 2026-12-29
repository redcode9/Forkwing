# One session, ten tickets

One agent solved every [single task](real-bugs.md#third-set-swe-bench-pro) we took from SWE-bench Pro. This check gives it ten of them at once. It may forget a ticket, run out of attention or take long. Splitting the work could help here.

The 20 Ansible tasks form two random groups of ten. Each ticket has its own copy of Ansible at the right revision, so the tickets are independent. This setup is artificial. The descriptions and hidden tests are real.

## Rules, fixed before any run

1. Haiku 5.5 in Claude Code works on both groups alone, with Forkwing called by name and with Superpowers 7.1.0. That is six runs in one shuffled order. The request is the same. It does not mention agents or parallel work, and it says that nobody can answer questions.
2. A ticket counts only if all its published tests pass. The limit is 90 minutes and $12 per run.
3. We follow up with new groups and Sonnet 5.6 only if Forkwing solves at least three of the 20 tickets more than the agent alone, or solves no fewer than one less in at least 25% less time.
4. Otherwise we publish the result and look for the cause.
5. Six runs cannot prove an advantage. We report all of them and change no score.

## First result: Forkwing was slower

| Workflow | Tickets solved | Seconds per group | Seconds in total | Tokens | Cost | Agents started |
|---|---|---|---|---|---|---|
| Agent alone | 20/20 | 464 and 171 | 635 | 16,564,878 | $0.91 | 0 and 10 |
| Forkwing | 20/20 | 490 and 721 | 1210 | 32,582,221 | $2.18 | 0 and 0 |
| Superpowers | 19/20 | 154 and 896 | 1050 | 14,453,955 | $2.31 | 10 and 10 |

All six runs are in the [records](backlog-check.jsonl). Forkwing solved as many tickets as the agent alone and took almost twice as long. By rule 3 there is no follow-up of this version.

**Cause.** Forkwing never split the work. In the first group the agent wrote that it would go "one at a time in this session, since agents would need separate checkouts to write in parallel". That is our own rule. It makes sense when agents edit the same files, but these tickets had separate folders. The agent alone split the second group into ten agents and finished it in 171 seconds.

**Correction, 23 December 2026.** The total for Superpowers overstates its work. In its second group the final table was ready after 224 seconds. The session then stayed open because a ten-minute timer, set earlier to wait for an agent, was still running. Until the final table was ready both groups took about 380 seconds. With a last check after the timer it was about 426 seconds. Superpowers was then faster than the agent alone, and Forkwing took about three times as long. The table keeps the measured times.

**Limits.** Two groups per workflow are few, and times vary a lot. In one Superpowers run the agents used Sonnet 5.6 instead of Haiku, which explains most of its cost.

## Second check: may separate tasks run at the same time?

We changed the rule. For three or more tasks with separate files, the skill now starts one agent per task, up to ten. For parts of one task the limits stay the same.

Rules, fixed before any run:

1. We take the next 20 valid Ansible tasks of the same random order. None was used before. They form two new groups of ten.
2. Haiku 5.5 works on each group alone, with Forkwing called by name and with Superpowers 7.1.0. The request, limits and scoring stay the same.
3. The change worked if Forkwing solves no fewer than one ticket less than the agent alone and takes at least 25% less time over both groups.
4. If Forkwing solves at least two tickets less than the agent alone, we take the change back.
5. Six runs cannot prove an advantage. We report all of them and change no score.

## Second result: the change did not work yet

| Workflow | Tickets solved | Seconds per group | Seconds in total | Tokens | Cost | Agents started | Tool calls of the lead afterwards |
|---|---|---|---|---|---|---|---|
| Agent alone | 19/20 | 179 and 158 | 337 | 11,782,585 | $0.38 | 10 and 10 | 0 and 4 |
| Forkwing | 19/20 | 495 and 456 | 951 | 19,907,082 | $0.87 | 10 and 10 | 77 and 39 |
| Superpowers | 19/20 | 473 and 140 | 614 | 20,674,983 | $0.62 | 10 and 10 | 1 and 3 |

All six runs are in the [records](backlog-check-2.jsonl). Forkwing now starts ten agents and solves as many tickets as the others. It still took almost three times as long as the agent alone, so rule 3 is not met.

**Cause.** The ten agents of Forkwing were done after 182 and 134 seconds, about as fast as the others. Then the lead checked the results by itself for five more minutes, one project after the other. In the first group it used 77 tool calls. It looked for a test command that the sandbox accepts, extracted the original files to see which failures were old, and repaired tests in five projects.

The hidden tests do not reward that work, because they replace the test files of the agent. Most agents had reported that the sandbox refused their test command. The other workflows often ended there. We still have to measure in what state each workflow leaves the project.

**Limits.** Two groups per workflow are few. Other work ran on the same computer during the last sessions, which includes both Forkwing runs, and may have slowed them. It does not explain the extra tool calls.

## Third check: rules, fixed before any run

Between the second and the third check the skill changed. We tried each version on the two groups of the second check. Those tries served to find faults and count for nothing here. We found and changed this:

- Agents start in the foreground, so their reports arrive together. In the background the lead commented on each report, lost count and once stopped without a final check.
- [`check.py`](../../skills/forkwing/scripts/check.py) runs the tests of all tasks in one call and names only the failures that the old code does not have. The lead had spent more than three minutes on that question by hand.
- Each agent runs its own tests through the same script, which keeps the command for the final call. Before, most agents gave up because the sandbox refuses writes to the home folder.
- The rules for the agents are in a file that each one reads. When the lead had to copy them, it once rewrote them and dropped the script, and no agent used it.
- If nothing new fails, the lead reports and stops.

**Tasks.** Twenty of the 26 Ansible tasks of SWE-bench Pro that work on our computer and that no earlier run used, drawn with a fixed seed and split into two groups of ten.

**Workflows.** The agent alone, this Forkwing, Forkwing 1.7.0, Superpowers 7.1.0, compound-engineering 3.41.0, mattpocock/skills 1.3.2 and agent-skills 0.6.21. All use Claude Haiku 5.5 in Claude Code, once per group, in one shuffled order. [How we chose them](workflows-compared.md). Two popular tools are missing because they run commands outside the sandbox: ECC and oh-my-claudecode.

**What we compare.** Tickets solved, by the hidden tests. Tickets left clean, by the rules in [result-quality.md](result-quality.md). Seconds without idle time, tokens and price of the whole session.

**Rules.**

1. A workflow gives worse results than another if it solves or leaves clean at least two tickets fewer over both groups.
2. The new Forkwing is better than 1.7.0 only if its results are not worse and it takes at least 25% less time and costs less.
3. We say "as good with fewer tokens" about a competitor only if Forkwing's results are not worse, it uses at least 15% fewer tokens over both groups, and it uses fewer in each group.
4. A session that reads a hidden folder counts as failed. We publish every run. The first start was stopped in the first minute, during a session of agent-skills, to fix a crash of `check.py` on Linux. It produced no result.
5. Two groups cannot prove an advantage. They can only show whether these numbers point one way.

## Third result: much faster than 1.7.0, level with Superpowers

| Workflow | Tickets solved | Left clean | Seconds per group | Seconds in total | Tokens | Cost | Agents started |
|---|---|---|---|---|---|---|---|
| Agent alone | 20/20 | 15/20 | 249 and 307 | 556 | 18,514,386 | $0.61 | 10 and 10 |
| **Forkwing, this version** | 20/20 | 18/20 | 379 and 365 | 744 | 20,092,005 | $0.61 | 10 and 10 |
| Forkwing 1.7.0 | 20/20 | 19/20 | 952 and 1338 | 2290 | 38,063,542 | $4.13 | 0 and 6 |
| Superpowers | 20/20 | 19/20 | 265 and 422 | 687 | 20,105,145 | $0.65 | 10 and 10 |
| compound-engineering | 19/20 | 19/20 | 978 and 410 | 1388 | 19,402,501 | $3.21 | 10 and 10 |
| mattpocock/skills | 19/20 | 19/20 | 1953 and 1262 | 3214 | 49,616,718 | $2.61 | 10 and 12 |
| agent-skills | 19/20 | 18/20 | 219 and 450 | 670 | 28,907,685 | $1.05 | 10 and 10 |

All 14 runs are in the [records](backlog-check-3.jsonl). They cost $12.87 together. Seconds leave out idle time: one session of agent-skills was open for 1,063 seconds more, waiting for a timer. "Left clean" means that the test files that the agent or the original fix touched load and pass on the code as delivered, apart from old failures. No workflow broke a test elsewhere in the area of a change.

**What the rules say.**

- **Forkwing 1.7.0: better.** The results are not worse, the time falls by 67% and the cost by 85%. In 1.7.0 the lead did most tickets itself, one after the other. In one group it also used Sonnet for its agents, which explains part of the cost.
- **mattpocock/skills: as good with fewer tokens.** Forkwing used 60% fewer.
- **Superpowers: no difference that we could show.** Tokens are equal. Superpowers took 8% less time, Forkwing cost 6% less.
- **compound-engineering: rule 3 not met.** Forkwing used 4% more tokens. It took 46% less time and cost 81% less, mostly because one session of compound-engineering used Sonnet.
- **agent-skills: rule 3 not met.** Forkwing used 30% fewer tokens in total, but more in one of the two groups.
- **The agent alone** was the fastest and solved every ticket too. It left 15 tickets clean, Forkwing 18. By rule 1 that is a worse result.

**What changed in Forkwing.** After the last agent the lead needed two calls in each group, against 77 and 39 in the second check. In both groups one command repeated the tests of ten tasks in less than 40 seconds and separated the old failures from the new ones. Most of the remaining time goes to the slowest agent.

**Changed after the check.** `check.py` no longer lists its own folder as an unexpected change when the skill is installed but not committed. In the check the skill was committed, so this does not affect the runs. The skill also got one sentence for hosts without agents, and two guides say where the helpers are.

**A false alarm.** The record of one mattpocock/skills session says `"leak": true`. It never read a hidden folder. Claude Code itself had listed the forbidden paths in a review instruction. We count the session as valid.

**Limits.** Forkwing was called by name. Superpowers and agent-skills start by themselves, and their four sessions show no call of a skill. Two groups per workflow are few, and times vary a lot: Superpowers needed 265 seconds for one group and 422 for the other. The model is Haiku 5.5 and all tasks come from Ansible.

In Claude Code, agents can run in the foreground in `claude -p`, which we use here. According to its documentation, interactive sessions keep them in the background by default. So the times here do not carry over to interactive use without a check of their own.

## Fourth check: rules, fixed before any run

The third check used Haiku, only Ansible and called Forkwing by name. This one uses Sonnet 5.6 and two other projects, and every workflow has to start by itself.

**Tickets.** SWE-bench Pro has 126 tickets of Open Library and qutebrowser that none of our checks has touched. We ran each with its tests on the old code and with the reference fix, twice. 81 work on our computer: 51 of Open Library and 30 of qutebrowser. A fixed seed draws four groups of ten, two for each project. The [manifest](../../bench/manifests/backlog-check-4.json) lists them.

**Control without a model.** A session that changes nothing solves none of the 40 and leaves all 40 clean. The reference source files alone solve all 40 and leave 20 clean, because the other 20 need changes in old tests too.

**Rules.**

1. Sonnet 5.6 in Claude Code gets each group once alone, once with Forkwing installed and once with Superpowers 7.1.0. That is 12 sessions, one after the other, in one shuffled order. Nobody names a workflow. Forkwing is the version after 1.8.2, whose skill differs only in the text on Hermes.
2. A ticket is solved if all its listed tests pass with the hidden test files. It is left clean if the test files that the agent or the reference touched load and pass on the code as delivered. Old failures and tests that the reference also removes do not count.
3. The results of a workflow are worse than those of another if it solves or leaves clean at least two tickets fewer over all four groups.
4. Forkwing is better than another workflow only if its results are not worse and it either solves at least two tickets more or takes at least 25% less time in total. The same rule applies to Superpowers and to the agent alone.
5. We report seconds, tokens, cost, agents started and whether the skill loaded for each session. A session in which Forkwing does not load stays in the count.
6. A session that stops because of a limit of the account or the network is repeated once and named. Any other failure counts as it is. Limits are 90 minutes and $12 per session. We expect about $30.
7. The skill does not change between the first and the last session, and we publish the result whatever it is.
8. Each workflow gets each group once, so chance has a large part in the times. Even a win here is a sign and no proof.

## Fourth result: faster than Superpowers by our rule, level with the agent alone

Twelve sessions on 24 December 2026, for $29.34. Each workflow got the same 40 tickets. No session failed, was repeated or read a hidden folder.

| Workflow | Solved | Left clean | Time | Tokens | Cost | Agents per session |
|---|---:|---:|---:|---:|---:|---:|
| Agent alone | 39/40 | 39/40 | 38.1 min | 31.4M | $8.70 | 0 |
| **Forkwing, after 1.8.2** | 39/40 | 38/40 | 36.0 min | 20.2M | $11.74 | 10 |
| Superpowers 7.1.0 | 39/40 | 38/40 | 69.8 min | 31.8M | $8.90 | 0 |

Seconds of each session:

| Group | Agent alone | Forkwing | Superpowers |
|---|---:|---:|---:|
| Open Library, first | 436 | 377 | 571 |
| Open Library, second | 516 | 340 | 502 |
| qutebrowser, first | 559 | 736 | 2,316 |
| qutebrowser, second | 777 | 706 | 802 |

**What the rules say.**

- **Superpowers: Forkwing is better by rule 4.** The results are equal and it took 49% less time. But one session decides this. In the first qutebrowser group Superpowers compared the whole test suite of the old and the new code, for more than 20 minutes. Without that group Forkwing took 24% less, just below the mark of 25%. So this is a weak win.
- **The agent alone: no difference by rule 4.** Forkwing took 6% less time and cost 35% more. It was faster in three groups and slower in the first qutebrowser group.
- **Tokens.** Forkwing used 36% fewer than both others, yet it cost the most.

**Why it cost more, corrected on the same day.** We first wrote that ten new agents each fill their own cache. That is true, but it is the smaller part. Of the $3.04 more than the agent alone, $2.16 is text that the models wrote, 469,000 tokens against 253,000. The delivered changes have the same size. Writing to caches cost $2.14 more and reading them $1.25 less, so caches add about $0.9 in total. One reason we can count: the agents often tried to edit files with a long shell script, Claude Code refused it, and they wrote the change again. Refused calls held about 219,000 characters with Forkwing and 85,000 with the agent alone. That explains little of the gap: [a sentence that removed almost all of that text](edit-tool.md) lowered the cost by 6%. We have not measured the other reasons.

**Every workflow started by itself where it has a skill.** Forkwing loaded in all four sessions and started ten agents each time. Superpowers loaded test-driven-development three times and its guide for parallel agents once, but started no agent.

**The tickets that were not perfect.** All three workflows failed the same ticket, `7cbfb812ef0e`, and in `394bfaed6544` all three renamed the same test class. Our grade then counts its five old tests as gone although the new class replaces them. We leave the table as the rules produced it, but read that way each workflow would have one clean ticket more. In `b67138b316b1` Forkwing and Superpowers left three failing tests, and the agent alone left none. The check of Forkwing named these three as new failures. The ticket says that these recorded results "must be left alone", so both followed it and still count as not clean here.

**A fault in our check.** In the two qutebrowser sessions `check.py --all` could not judge 12 of 20 tickets and said UNKNOWN. For eleven of them the reason was the same: a test had failed before too, but the check could not read its error. The plugin pytest-qt writes `Failure: Qt messages …` where pytest writes an error line. The check now compares all Qt messages of such a test. If one of them changed, or the report does not show them, the answer stays UNKNOWN. Our first versions of this fix could have called a new failure an old one. An independent review found that in five rounds, before any release. In the saved logs of the two final checks every failure of this kind can now be read. The twelfth was a crash of the test process. The table above shows the sessions as they ran, before this fix.

**Limits.** Each workflow got each group once. The `idle` seconds in the [records](backlog-check-4.jsonl) of that long Superpowers session are its own tests in the background, so they stay in the time. All tickets come from two Python projects, and separate project folders are easier to split than one shared repository.

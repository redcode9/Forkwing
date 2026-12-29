# Do agents write less if they use the edit tool?

In the [fourth backlog check](backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) Forkwing cost 35% more than the agent alone. The agents had written almost twice as much text for changes of the same size. Part of it was lost: they put edits into long shell scripts, Claude Code refused these, and they wrote the change again.

The skill told the lead to use the edit tool, but not the agents. We tried this addition to the file that each agent reads, [worker.md](../../skills/forkwing/references/worker.md):

> Change files only with the host's edit and write tools, several edits in one message. Hosts often refuse a shell command or script that writes files, and then you have to write all of it again.

**Result: it is not in the skill.** In the first test the cost fell by 6%, and our rule asked for 10%. In the [second test](#result-of-the-second-test), which asked about time, the sessions took 82% longer.

One trial on a group of the earlier check looked good: 2,700 characters in refused calls instead of 88,000, and $2.72 instead of $3.21. We chose the sentence with that group in mind, so the trial counts for nothing here.

## Rules, fixed before the runs

1. 40 tickets that no check has used, from the same [81 that work on our computer](backlog-check.md#fourth-check-rules-fixed-before-any-run): three groups of ten from Open Library and one from qutebrowser. The [manifest](../../bench/manifests/edit-tool.json) lists them.
2. Sonnet 5.6 in Claude Code gets each group once with the skill of 1.8.3 and once with the new sentence, one session after the other. The first group starts with the old skill, the second with the new one, and so on. Nobody names Forkwing.
3. Solved and left clean are counted as in the fourth check.
4. The sentence ships only if it solves and leaves clean at most one ticket fewer than the old text over all groups, costs at least 10% less in total and takes at most 5% more time.
5. We also report the characters in refused calls and the tokens written.
6. A session that stops because of a limit of the account or the network is repeated once and named. We expect about $24 and publish the result whatever it is.

## Result

Eight sessions on 24 December 2026, all on Sonnet 5.6, none repeated.

| 40 tickets, four sessions each | Text of 1.8.3 | New sentence | Difference |
|---|---:|---:|---:|
| Solved | 40 | 40 | none |
| Left clean | 40 | 40 | none |
| Cost | $9.62 | $9.03 | -6% |
| Time | 23.7 min | 18.5 min | -22% |
| Refused calls | 44 | 17 | -61% |
| Characters in refused calls | 147,557 | 6,448 | -96% |
| Tokens written | 367,372 | 331,244 | -10% |

- **By rule 4 the sentence does not ship.** It met the limits for solved tickets and time, but not the one for cost.
- **Refused scripts were not the main cause.** Almost all of that lost text is gone, but the saving, 6%, is much smaller than the gap of 35%. We have not measured the other reasons.
- **The time is a hint, not a proof.** The new sentence was faster in all four groups, but four of the five minutes come from the qutebrowser group. We had not made time a goal, so we do not turn it into one now. A new test on other tickets could.
- **One change during the runs.** Before the two qutebrowser sessions we added [quiet_crash.c](../../bench/quiet_crash.c) to that test environment, so that crashing Qt tests open no window on the Mac. Both sessions had it. All 918 test results of the ten reference solutions stayed the same.
- **Cost.** The eight sessions cost $18.65 and the trial before them $2.72.

[Data of the eight sessions](edit-tool.jsonl)

## Where the rest of the cost comes from

After the test we split the text of the 20 saved sessions by purpose, without new runs. Tokens per kind are estimates: a count of characters and calls that meets the billed total of each session within 7%. The table compares the four sessions of the agent alone with the four of Forkwing in the fourth backlog check, 40 tickets each.

| Extra text of Forkwing | About |
|---|---:|
| Text in refused calls | $0.51 |
| More calls, 875 against 381 | $0.46 |
| Thinking | $0.39 |
| Final reports of the agents | $0.21 |
| Tests written with the edit tool | $0.19 |
| Calls of the check | $0.18 |
| Task descriptions for the agents | $0.10 |
| Everything else together | $0.07 |
| Not explained by the estimate | $0.05 |
| **Total, from the bill** | **$2.16** |

- **Why the sentence saved so little.** In the test, refused calls and other scripts fell by about $0.85. The same edits then went through the edit tool, which repeats the old lines and takes more calls, and that brought back about $0.61.
- **Larger tests are not the reason.** The delivered tests have 13% more characters than those of the agent alone, and the delivered code has 12% fewer.
- **Starting 40 agents** wrote caches for $0.89. Half as many agents would save at most about $0.45, 4% of the total.
- **Not split:** what the agents put into their caches after the start, about $3.2 of the $11.74.
- **No single change in this split reaches 10%.** So we plan no further paid test for the cost alone.
- **Time.** Forkwing was faster than the agent alone in three of the four groups, by 9% to 34%, and 32% slower in the other one. In total it took 6% less time, which by our rule is no difference.

## Second test, for time: rules, fixed before the runs

In the first test the sentence took 22% less time, but time was not its goal. This test asks only that question, on new tickets.

1. 30 tickets of Ansible that none of our checks has used. SWE-bench Pro has 42 of them, and 32 work on our computer. A fixed seed draws three groups of ten. The [manifest](../../bench/manifests/edit-tool-time.json) lists them. A session that changes nothing solves none of the 30, and the reference fixes solve all.
2. Sonnet 5.6 in Claude Code gets each group twice with the skill of 1.8.4 and twice with the new sentence. That is 12 sessions in six pairs, one session after the other. The text that starts changes from pair to pair. Nobody names Forkwing.
3. Solved and left clean are counted as in the first test, here out of 60 per text.
4. The sentence ships only if all of this holds: it solves at most one ticket fewer and leaves at most one fewer clean, it takes at least 10% less time in total, it is faster in at least four of the six pairs, and it does not cost more.
5. A session that stops because of a limit of the account or the network is repeated once and named. Any other failure counts as it is.
6. We expect about $30 and publish the result whatever it is. If the sentence fails here, we drop it and do not test it a third time.

## Result of the second test

Twelve sessions on 24 December 2026, all on Sonnet 5.6, none repeated.

| 30 tickets, twice per text | Text of 1.8.4 | New sentence | Difference |
|---|---:|---:|---:|
| Solved, of 60 | 58 | 59 | +1 |
| Left clean, of 60 | 60 | 60 | none |
| Time | 52.8 min | 96.1 min | +82% |
| Faster in | 5 pairs | 1 pair | |
| Cost | $19.37 | $16.95 | -13% |
| Refused or failed calls | 117 | 39 | -67% |
| Characters in these calls | 543,562 | 16,185 | -97% |
| Tokens written | 817,687 | 637,812 | -22% |

| Minutes per pair | Text of 1.8.4 | New sentence |
|---|---:|---:|
| Group 1, first round | 12.9 | 25.7 |
| Group 1, second round | 11.3 | 14.6 |
| Group 2, first round | 9.5 | 6.7 |
| Group 2, second round | 6.2 | 6.7 |
| Group 3, first round | 6.4 | 9.2 |
| Group 3, second round | 6.6 | 33.3 |

- **By rule 4 the sentence does not ship, and by rule 6 we drop it.** It failed both limits for time. The hint of the first test was not confirmed.
- **The cost does not save it.** Here the cost fell by 13%, more than the 10% that the first test asked for. That test is over, and this one had its own rule.
- **Our own check explains a large part of the extra time.** An agent can ask whether one failing test is older than its change. The check then also looked for every other test that uses a changed file, in all ten projects, and that took minutes. With files already changed, such a check ran up to 25 times in the sessions with the new sentence and up to 13 times in the others. One was open, or an agent waited for its output, during about 56 of the 96 minutes against 26 of 53. Other agents often worked at the same time, so not all of this delayed the end. We do not know whether the sentence leads to more of these checks or whether this is chance.
- **One session of 33 minutes** also lost ten of them to a test run that an agent started on its changed code and that hung until the time limit. Without this pair the new sentence is still 36% slower.
- **The slow check is a defect of Forkwing.** Both texts had it, and we changed nothing during the runs. [Release 1.8.5](../../CHANGELOG.md) fixes it.
- **Cost.** The twelve sessions cost $36.32, more than the $30 we expected.

[Data of the twelve sessions](edit-tool-time.jsonl)

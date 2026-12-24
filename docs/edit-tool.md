# Do agents write less if they use the edit tool?

In the [fourth backlog check](backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) Forkwing cost 35% more than the agent alone. The agents had written almost twice as much text for changes of the same size. Part of it was lost: they put edits into long shell scripts, Claude Code refused these, and they wrote the change again.

The skill told the lead to use the edit tool, but not the agents. We tried this addition to the file that each agent reads, [worker.md](../skills/forkwing/references/worker.md):

> Change files only with the host's edit and write tools, several edits in one message. Hosts often refuse a shell command or script that writes files, and then you have to write all of it again.

**Result: it helped, but less than we had asked for, so it is not in the skill.** The cost fell by 6%, and our rule asked for 10%.

One trial on a group of the earlier check looked good: 2,700 characters in refused calls instead of 88,000, and $2.72 instead of $3.21. We chose the sentence with that group in mind, so the trial counts for nothing here.

## Rules, fixed before the runs

1. 40 tickets that no check has used, from the same [81 that work on our computer](backlog-check.md#fourth-check-rules-fixed-before-any-run): three groups of ten from Open Library and one from qutebrowser. The [manifest](../bench/manifests/edit-tool.json) lists them.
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
- **Refused scripts were not the main cause.** Almost all of that lost text is gone, and most of the extra cost is still there. The agents write more for other reasons, which we have not measured.
- **The time is a hint, not a proof.** The new sentence was faster in all four groups, but four of the five minutes come from the qutebrowser group. We had not made time a goal, so we do not turn it into one now. A new test on other tickets could.
- **One change during the runs.** Before the two qutebrowser sessions we added [quiet_crash.c](../bench/quiet_crash.c) to that test environment, so that crashing Qt tests open no window on the Mac. Both sessions had it. All 918 test results of the ten reference solutions stayed the same.
- **Cost.** The eight sessions cost $18.65 and the trial before them $2.72.

[Data of the eight sessions](edit-tool.jsonl)

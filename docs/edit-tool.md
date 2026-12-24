# Do agents write less if they use the edit tool?

In the [fourth backlog check](backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) Forkwing cost 35% more than the agent alone. The agents had written almost twice as much text for changes of the same size. Part of it was lost: they put edits into long shell scripts, Claude Code refused these, and they wrote the change again.

The skill told the lead to use the edit tool, but not the agents. The file that each agent reads, [worker.md](../skills/forkwing/references/worker.md), now says it too.

One trial on a group of the earlier check looked good: 2,700 characters in refused calls instead of 88,000, and $2.72 instead of $3.21. We chose the sentence with that group in mind, so the trial counts for nothing here.

## Rules, fixed before the runs

1. 40 tickets that no check has used, from the same [81 that work on our computer](backlog-check.md#fourth-check-rules-fixed-before-any-run): three groups of ten from Open Library and one from qutebrowser. The [manifest](../bench/manifests/edit-tool.json) lists them.
2. Sonnet 5.6 in Claude Code gets each group once with the skill of 1.8.3 and once with the new sentence, one session after the other. The first group starts with the old skill, the second with the new one, and so on. Nobody names Forkwing.
3. Solved and left clean are counted as in the fourth check.
4. The sentence ships only if it solves and leaves clean at most one ticket fewer than the old text over all groups, costs at least 10% less in total and takes at most 5% more time.
5. We also report the characters in refused calls and the tokens written.
6. A session that stops because of a limit of the account or the network is repeated once and named. We expect about $24 and publish the result whatever it is.

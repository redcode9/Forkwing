# Does the lead run the complete check?

In our [test with six traps](trap-tickets.md) the lead skipped the complete check in 12 of 36 sessions. Two of the three broken results came from these sessions. The next version changes the instructions. This test asks whether that works.

## What changed after 1.8.9

- **Instructions.** The skill makes the complete check the next call after the reports and says why. Every agent ends its report with a line that old tests have not run yet, and with the command for the lead.
- **A quick try no longer hides the tests.** The check used to keep only the last command of a task. Now it also keeps the last test that passed, if the last command is not a known test command.
- **Fewer false "nothing new fails".** If old tests use the changed code and no known test command was given for their folder, the result says so and asks for one. Old tests that crash before and after the change, or do not finish in time, are still only listed.
- **Every project gets its own share.** Up to 40 old test files run in each project, not in all projects together. The limit of 60 seconds for all of them stays, and another 60 for the old code.

We replayed the one failed session with a complete check. The old script said "nothing new fails" after 10 seconds. The new one named the four broken tests after 12. In three saved sessions with ten projects the check took 42 seconds instead of 38, 103 instead of 43 and 86 as before. This replay is how we built the change, so it proves nothing about new tickets.

## Rules, fixed before any run

1. **Two versions.** Forkwing 1.8.9 and the new version, both called by name, with Haiku 5.5 in Claude Code. The new version is the skill in the commit that contains these rules. It does not change until the last session is over.
2. **Tickets.** 36 Ansible tickets, drawn at random from the 43 that the trap test did not use, in 12 groups of three neighbors in time. Each version does each group three times, 72 sessions in total. The [manifest](../bench/manifests/final-check.json) fixes groups and order. One session runs at a time.
3. **Measure.** The number of sessions in which the lead starts a check that looks for old tests, and then sees its result. A [program](../bench/final_check.py) decides. On the 36 sessions of the trap test it agrees with our reading in all 36.
4. **Success** needs both: a chance of at most 5% in Fisher's one-sided exact test, and at most three solved tickets fewer of 108.
5. **Broken tests.** We also publish how many tickets each version leaves broken, by the program of our [earlier count](broken-results.md). We expect too few for a comparison. If the new version leaves more, the first line of the result says so.
6. Without a success we claim nothing and look for another repair.
7. A session stopped by a limit of the account, the network or this computer is repeated and listed. Everything else counts.
8. We expect about $8 and start no more above $14. After the first 24 sessions we look at cost and errors only, with a program that prints no grades. An unfinished test claims nothing.
9. If the lead runs the check in 67% of the sessions with 1.8.9 and in 95% with the new version, this size finds it in 90 of 100 cases. With 90% it is 70.

**Limits, known before.** The check is a step, not a result: more checks do not prove fewer broken tests. We have worked with all these tickets in earlier tests, one project and one small model. Projects in one session are up to 253 days apart, so a newer one can contain the solution of an older ticket. That risk is the same for both versions. Each group comes back three times, so the 36 sessions are not fully independent and the test is weaker than rule 9 says.

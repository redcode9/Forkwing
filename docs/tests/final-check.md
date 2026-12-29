# Does the lead run the complete check?

In our [test with six traps](trap-tickets.md) the lead skipped the complete check in 12 of 36 sessions. Two of the three broken results came from these sessions. Version 1.8.10 changes the instructions. This test asks whether that works.

## Result: yes, in every session

| 36 sessions each | Ran the complete check | Tickets solved | Left broken, by the program | Median minutes | Cost |
|---|---:|---:|---:|---:|---:|
| Forkwing 1.8.9 | 30 | 105 of 108 | 5 | 3.9 | $3.83 |
| **Forkwing 1.8.10** | **36** | **104 of 108** | **4** | **3.6** | **$3.51** |

**This is a success by our rules.** If the version made no difference, a result at least this good would happen in 1.25% of cases, and our limit was 5%. One solved ticket fewer is within the three that we allowed. The new version was tested before it had a number, and its skill is the one in 1.8.10.

**It does not show fewer broken tests.** Five against four is no difference, and the count says little here:

- Six of the nine are ansible-48, three in each version. Its unit tests give no result on our computer, even with the old code, and the program counts a missing grade as broken. In all six sessions the agent only added files to that project and changed none.
- Two are ansible-29, one in each version. The agent put a new test class into the middle of a file, so four old tests now belong to another class. They still pass.
- One is ansible-20 with 1.8.9. The agent deleted a test file and wrote new tests in another folder. The two tests that the program counts would still pass on the new code, but the agent's version has neither in its old place. A third test had to go, because the ticket removes what it tests.

So in these 72 sessions we found no old test that now fails although the ticket's own solution keeps it. We read these cases after the grades, and the table keeps the numbers of the program.

- **1.8.9 did better than before.** It ran the check in 30 of 36 sessions, and in 24 of 36 in the trap test. The tickets are different, so we do not know why.
- **The check takes longer.** Half of the complete checks took more than 26 seconds, with 1.8.9 more than 16. More old tests run now. Whole sessions did not get longer.
- **The new warning came at the wrong time.** The new version can say that no known test command ran some old tests. It did so five times in three sessions, always in a later check of only some projects, after a first check had covered them all. So the warning was right for that call and unnecessary for the session. It led to no new failure in this test.
- All 72 sessions ended normally, for $7.35 in total. None was repeated or left out.
- One record of 1.8.9 says `"leak": true`. The agent's command was refused, and the refusal named a hidden folder. It read nothing, so the session counts. We decided that before we saw any grade.
- After the commit that fixed these rules, and before the first session, a review led to two more commits with repairs of the skill. The tested version contains them.
- The grading stopped once, before it printed anything, because Git still wrote into a temporary copy that was being deleted. We turned that off and continued from the saved test runs.

The [records](final-check.jsonl) have one line per session.

## What changed after 1.8.9

- **Instructions.** The skill makes the complete check the next call after the reports and says why. Every agent ends its report with a line that old tests have not run yet, and with the command for the lead.
- **A quick try no longer hides the tests.** The check used to keep only the last command of a task. Now it also keeps the last test that passed, if the last command is not a known test command.
- **Fewer false "nothing new fails".** If old tests use the changed code and no known test command was given for their folder, the result says so and asks for one. Old tests that crash before and after the change, or do not finish in time, are still only listed.
- **Every project gets its own share.** Up to 40 old test files run in each project, not in all projects together. The limit of 60 seconds for all of them stays, and another 60 for the old code.

We replayed the one failed session with a complete check. The old script said "nothing new fails" after 10 seconds. The new one named the four broken tests after 12. In three saved sessions with ten projects the check took 42 seconds instead of 38, 103 instead of 43 and 86 as before. This replay is how we built the change, so it proves nothing about new tickets.

## Rules, fixed before any run

1. **Two versions.** Forkwing 1.8.9 and the new version, both called by name, with Haiku 5.5 in Claude Code. The new version is the skill in the commit that contains these rules. It does not change until the last session is over.
2. **Tickets.** 36 Ansible tickets, drawn at random from the 43 that the trap test did not use, in 12 groups of three neighbors in time. Each version does each group three times, 72 sessions in total. The [manifest](../../bench/manifests/final-check.json) fixes groups and order. One session runs at a time.
3. **Measure.** The number of sessions in which the lead starts a check that looks for old tests, and then sees its result. A [program](../../bench/final_check.py) decides. On the 36 sessions of the trap test it agrees with our reading in all 36.
4. **Success** needs both: a chance of at most 5% in Fisher's one-sided exact test, and at most three solved tickets fewer of 108.
5. **Broken tests.** We also publish how many tickets each version leaves broken, by the program of our [earlier count](broken-results.md). We expect too few for a comparison. If the new version leaves more, the first line of the result says so.
6. Without a success we claim nothing and look for another repair.
7. A session stopped by a limit of the account, the network or this computer is repeated and listed. Everything else counts.
8. We expect about $8 and start no more above $14. After the first 24 sessions we look at cost and errors only, with a program that prints no grades. An unfinished test claims nothing.
9. If the lead runs the check in 67% of the sessions with 1.8.9 and in 95% with the new version, this size finds it in 90 of 100 cases. With 90% it is 70.

**Limits, known before.** The check is a step, not a result: more checks do not prove fewer broken tests. We have worked with all these tickets in earlier tests, one project and one small model. Projects in one session are up to 253 days apart, so a newer one can contain the solution of an older ticket. That risk is the same for both versions. Each group comes back three times, so the 36 sessions are not fully independent and the test is weaker than rule 9 says.

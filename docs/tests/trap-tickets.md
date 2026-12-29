# Six tickets with a trap: does Forkwing help an agent to repair what it breaks?

Broken results are [rare](broken-results.md), and today's check names all that we found. A name is not a repair. So this check repeats the tickets that are known to go wrong.

## Result: no success, and Forkwing left more broken

| 36 sessions each | Trap left broken | Trap solved | Median minutes | Cost |
|---|---:|---:|---:|---:|
| Agent alone | 1 | 36 | 7.2 | $10.98 |
| Agent told to check | 1 | 36 | 8.1 | $15.45 |
| **Forkwing 1.8.9** | **3** | **36** | **3.8** | **$3.47** |

**Forkwing did not succeed against either rival.** The chance that Forkwing gets a result at least this good without any real effect is 94% in both comparisons, and our limit was 5%. One free sentence did better than Forkwing here. It needs no tool, but its sessions cost 41% more than those of the agent alone. Three against one is also too little to say that Forkwing breaks more.

- **The traps caught almost nobody this time.** In the count the agent alone had broken five of these six tickets. Here it broke 1 of 36. The first time may have been bad luck, or three tickets instead of ten may help. We cannot separate the two.
- **Time and cost were not the question.** Forkwing took about half the time and a third of the cost of the agent alone. With ten tickets and Sonnet 5.6 it [cost more](backlog-check.md), so this says something about three tickets with Haiku 5.5 only.
- All 108 sessions ended normally, for $29.90 in total. None was repeated or left out. No session removed more old assertions than the reference fix.

The [records](trap-tickets.jsonl) have one line per session. The program that graded our [earlier count](broken-results.md) graded them, after the last session.

### Why Forkwing failed three times

We read the 36 sessions of Forkwing after the grades, so this explains the result and proves nothing.

| Did the lead run the complete check? | Sessions | Left broken |
|---|---:|---:|
| Yes | 24 | 1 |
| No | 12 | 2 |

"Complete" means that `check.py` also looked for old tests that use the changed code.

- **Where it ran, it could help.** In five sessions with ansible-79 the lead ran it. It named a new failure each time, and all five ended with nothing broken.
- **In a third of the sessions the lead skipped it.** The lead repeated some tests of each project, by hand or with a call that does not look for old tests, and stopped there. Two of the three failures come from these sessions.
- **Once it ran and could not see.** The script keeps only the last command of each task. In that session it was a short Python line, not a test. So the script had no way to start the old tests of that project. It listed them as "not run" next to "nothing new fails", and the agent delivered.

The next version has to repair both: the complete check must not depend on one more step at the end, and a check without tests must not look like a good one. New tickets have to show whether that works.

## Rules, fixed before any run

1. **Traps.** All six Ansible tickets that any way of working left broken in our [count](broken-results.md): 12, 46, 49, 55, 68 and 79. The agent alone had broken five of them, Forkwing three and Superpowers two. Tickets chosen for bad luck look better the next time, and this helps the agent alone most.
2. **Companions.** Every session has three tickets: one trap and two others from an older state of Ansible, always the same two for a trap. A newer state can contain the solution of an older ticket. We checked that no companion has more lines of the trap's solution than the trap's own project. Only the trap counts.
3. **Three ways.** The agent alone, the agent told to check, and Forkwing 1.8.9 called by name, with Haiku 5.5 in Claude Code. Each way does each trap in six sessions, 108 in total. The [manifest](../../bench/manifests/trap-tickets.json) fixes tickets and order. One session runs at a time.
4. **The agent told to check** gets the usual request and this: "Before you finish, also run the existing tests that use the code you changed, compare failures with the code before your change, and repair everything that you broke." It costs nothing, so it is the strongest rival.
5. **Measure.** The number of sessions that leave the trap broken, by the rule and program of the count. A session without a grade counts as broken. An agent may change an old test, because some must change. We publish how many old assertions each session removed, and read every session in which more are gone than the reference fix removes. This reading never changes the count.
6. **Success against a rival** needs both: fewer broken traps with a chance of at most 5% in a one-sided exact test within each ticket, and at most three solved traps fewer of 36. The main question is the agent alone. The agent told to check is reported by the same rule.
7. Without a success we claim nothing. If Forkwing does not succeed against the agent told to check, the project page says that one free sentence did as well in this test, or better if it left fewer broken.
8. All sessions on a computer share one temporary folder, and earlier ones had left copies of Ansible there. We deleted them, and the program deletes new ones after every session.
9. A session stopped by a limit of the account, the network or this computer is repeated and listed. Everything else counts.
10. We expect $10 to $16, look at cost and errors after the first 18 sessions, but not at the grades, and start no more above $25. An unfinished check claims nothing.
11. If the agent alone leaves half of the traps broken and Forkwing one in six, this size finds it in 89 of 100 cases. With 5 of 12 against one in six it is 68, with one in three only 39. This simulation gives every trap the same rate.

**Limits, known before.** Six tickets of one project say something about these tickets, not about how often work breaks. Tickets 68 and 79 gave us the idea for the check. We know all six traps. The skill does not mention them.

## Changes after the start

After the first 18 sessions, on 25 December 2026:

- **The cost stop moves from $25 to $35.** The 18 sessions cost $4.52, so all 108 need about $27 and the old stop would have ended the check early. No session had failed. Tickets, order, measure and rules for success stay the same.
- **We saw grades that rule 10 told us not to look at.** The cost report also showed which tickets were solved: all 54, in every way of working. It did not show which old tests were broken, the main measure, and we have not looked at it. Solved traps are the second condition of rule 6, so we know that part for these 18 sessions. We chose the new stop after this mistake, but from the cost alone.

## An older weakness that this plan showed

In our earlier checks with ten tickets per session, a newer project folder could contain the solution of an older ticket. We searched the tool calls of 42 saved sessions for reads across folders. One session had moved its own work from a wrong folder. We found no copied solution. The risk was the same for every way of working.

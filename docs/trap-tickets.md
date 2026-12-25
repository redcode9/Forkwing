# Six tickets with a trap: does Forkwing help an agent to repair what it breaks?

Broken results are [rare](broken-results.md), and today's check names all that we found. A name is not a repair. So this check repeats the tickets that are known to go wrong.

## Rules, fixed before any run

1. **Tickets.** All six Ansible tickets that any way of working left broken in our [count](broken-results.md): 12, 46, 49, 55, 68 and 79. The agent alone had broken five of them, Forkwing three and Superpowers two. Tickets chosen for bad luck look better the next time, and this helps the agent alone most.
2. **Three ways.** The agent alone, the agent told to check, and Forkwing 1.8.9 called by name. Each does all six tickets in one session, eight times, with Haiku 5.5 in Claude Code. That is 24 sessions. The order of the tickets changes with the seed, and all sessions run in one shuffled order.
3. **The agent told to check** gets the usual request and this: "Before you finish, also run the existing tests that use the code you changed, compare failures with the code before your change, and repair everything that you broke." It costs nothing, so it is the strongest rival.
4. **Measure.** The number of tickets per session that are broken, by the same rule and program as in the count. A ticket without a grade counts as broken.
5. **Success against a rival** needs both: fewer broken tickets with a chance of at most 5% in a one-sided exact permutation test over the sessions, and at most three solved tickets fewer of 48. The main question is the agent alone. The agent told to check is reported by the same rule.
6. Without a success we claim nothing. If the agent told to check does as well as Forkwing, we say so on the project page.
7. A session stopped by a limit of the account, the network or this computer is repeated and listed. Everything else counts.
8. We expect about $8, look at the cost after every six sessions and start no more above $20. An unfinished check claims nothing.
9. If the agent alone breaks 3 of 6 tickets and Forkwing 1, this size finds it in 95 of 100 cases. With 2.5 against 1 it is 77, with 2 against 1 only 47. This simulation treats tickets as independent.

**Limits, known before.** Six tickets of one project say something about these tickets, not about how often work breaks. Tickets 68 and 79 gave us the idea for the check. An early Forkwing and the other ways have worked on all six tickets, so we know the traps, and the skill does not mention them.

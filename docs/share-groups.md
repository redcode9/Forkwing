# When some tasks share code

In the [check on new tickets](shared-check-2.md) one of six Forkwing sessions started no agent. Its reason: the tickets are small and three of them share code. Another session put the linked tickets of the same bundle together, started three agents and was faster. The skill said to put linked tasks together, but not what to do when several groups remain.

**The change.** One sentence in step 1: "If two or more groups remain, go on with step 2, also when the tasks look small."

## Rules, fixed before any run

1. The bundle is openlibrary-2, where the problem came up. So this is a development test and no evidence about other projects or workflows.
2. Four sessions with the skill of 1.8.2 and four with the new sentence, in turn, with Sonnet 5.6 and Forkwing called by name. Limits as in the check on new tickets. We expect about $10.
3. We keep the sentence only if the four new sessions solve at least as many tickets, break no more tests in the hidden test files, start agents in more sessions, and have no higher median time.
4. We report every session. Without a clear result the skill stays as it is.

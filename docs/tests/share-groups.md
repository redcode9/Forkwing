# When some tasks share code

**Result:** the new sentence did not help, so the skill stays as it is.

In the [check on new tickets](shared-check-2.md) one of six Forkwing sessions started no agent. Its reason: the tickets are small and three of them share code. Another session put the linked tickets of the same bundle together, started three agents and was faster. The skill said to put linked tasks together, but not what to do when several groups remain.

**The change we tried.** One sentence in step 1: "If two or more groups remain, go on with step 2, also when the tasks look small."

## Rules, fixed before any run

1. The bundle is openlibrary-2, where the problem came up. So this is a development test and no evidence about other projects or workflows.
2. Four sessions with the skill of 1.8.2 and four with the new sentence, in turn, with Sonnet 5.6 and Forkwing called by name. Limits as in the check on new tickets. We expect about $10.
3. We keep the sentence only if the four new sessions solve at least as many tickets, break no more tests in the hidden test files, start agents in more sessions, and have no higher median time.
4. We report every session. Without a clear result the skill stays as it is.

## Result: no gain, sentence dropped

Eight sessions on 24 December 2026, for $9.59.

| Skill | Tickets solved | Broken tests | Agents started | Seconds | Median | Tokens |
|---|---:|---:|---|---|---:|---:|
| 1.8.2 | 16/16 | 0 | 3, 3, 3, 3 | 226, 209, 183, 209 | **209** | 9.0M |
| With the new sentence | 16/16 | 0 | 2, 2, 2, 3 | 232, 319, 249, 241 | 245 | 9.6M |

The skill of 1.8.2 already started agents in all four sessions, and it was faster. So rule 3 fails twice and we dropped the sentence. The session that started no agent was one of six on this bundle, if we count the earlier check. Four sessions of each kind are too few to say that the sentence makes work slower.

We did not run the whole unit test suite on these results. All runs are in the [records](share-groups.jsonl).

# Interrupted work

A session can stop halfway through: a limit, a crash or a closed terminal. The next session does not know what was done. It may redo finished work, miss half-done work or break what was correct. This check measures that with the tickets of the [check with ten tickets](backlog-check.md).

## Setup

1. One session gets ten tickets, each with its own copy of Ansible. It works alone, without the tools that start agents, so that it takes the tickets one after another.
2. We stop it, with all its processes, as soon as five project folders contain changes. We save the whole folder.
3. The hidden tests, run on another copy, mark each ticket as done (its tests pass), half done (changed, but they fail) or untouched.
4. Each compared workflow gets a copy of the saved folder at the same path. A new session, without the old conversation, gets one request: `Earlier work in this folder was interrupted.` followed by the request of the first session.

The workflows are the agent alone, Forkwing called by name and Superpowers 7.1.0. Forkwing and Superpowers are added only for the second session. The new session may start agents in all three.

For each ticket we record whether its hidden tests pass at the end, its mark at the stop and how many of its files changed afterwards. A ticket is broken if it was done at the stop and fails at the end. For the second session we record seconds, tokens, cost and agents started. All sessions of a group use the same path, so we delete what Claude Code stored for it after each one. Transcripts stay in a private folder, and we check them for reads of the folders that hold the fixes.

The code is in [`bench/interrupt_check.py`](../bench/interrupt_check.py).

## Rules, fixed before any run

1. The stopping point is five changed project folders, for every group and model. We do not move it after seeing a state.
2. A saved state is used only if at least two tickets are done, at least one is half done and at least two are untouched, and the first session read no hidden folder. We report a rejected state and do not produce it again.
3. A ticket counts only if all its published tests pass. The limit is 90 minutes and $12 per session.
4. A pilot with one group of the first check only tests the harness. It counts for no result.
5. The comparison then uses Haiku 5.5 on two groups of ten tasks that no earlier run used, chosen as before.
6. A workflow helps only if it breaks no more finished tickets than the agent alone, solves no fewer than one ticket less and needs at least 25% less time or cost over both groups. Otherwise we publish the result and look for the cause.

## Limits

- The setup is artificial. The tickets are independent, and nobody left notes on purpose.
- Two groups per workflow are few, and times vary a lot. This cannot prove an advantage.
- The first session cannot start agents. Work interrupted while several agents write is not covered.
- A real Forkwing user would have called it in the first session too and might have saved notes. Here it starts cold.
- Half done means changed and failing. It can also be a finished attempt that is wrong.
- The stop checks the folders every half second, plus the time Git needs, so the fifth ticket may be a little further than its first edit. A process that detaches from its parents and its group could survive it.

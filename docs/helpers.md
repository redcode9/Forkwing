# Which ready-made helpers are worth it?

Every helper costs the agent something to read. So we chose from two sources: what agents lost in our own saved sessions, and what studies measured. A helper stays only if a test shows that it pays.

## Where the sessions lost most

We counted 116 saved sessions of Claude Code from 25 to 27 December 2026, most on Python projects and some that built programs from an empty folder. Many repeat the same tickets.

| What | Found |
|---|---|
| Commands that the host refused | 875 of 10,480 calls, in 113 of 116 sessions |
| Text that the agents wrote for them and lost | 14.6% of everything they wrote |
| Common reasons | variables and loops, `NAME=value` before a command, code in quotes or after `<<`, files outside the project |

The refusals are right: the host cannot see what such a command will do. The agent can write most of them in a plain form from the start. So the skill now says how, and gives no new permission. In [six new wishes](tests/look.md) refused commands fell from 11 to 2.

## Decisions

| Helper | Decision | Why |
|---|---|---|
| `look.py`, see the result like a user | [Kept after two tests](tests/look.md) | Agents wrote their own browser scripts in nearly every session with something to see |
| Rule for plain commands | Kept | The numbers above, tested together with `look.py` |
| Report of broken files, lost and switched-off tests in `check.py` | **Built and dropped** | In 114 saved changes of agents it found no broken file. All switched-off tests it named were ordinary conditions, and tests were gone in 3. That is not worth 186 lines. |
| Try a piece of project code | Waits | The rule for plain commands may be enough |
| Find definitions and callers | Waits | Agents already do it well with one search. We could not show a gain. |
| Server, database, data files | Not now | The six programs of [set 3](tests/scenarios.md) use all three. In the sessions with the new version we found no failed command that such a helper would have saved. |

All helpers are single Python files without libraries. Python starts in about 70 ms here and a Go program in 26 ms, but that would need one file for each system that nobody can read. Next to the seconds of a model answer the difference does not count.

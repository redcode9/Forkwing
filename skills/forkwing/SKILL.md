---
name: forkwing
description: Use this skill when the user hands over several tickets, issues, bugs or tasks at once, wants work split between agents or interrupted work continued, or plans a risky change such as a data migration. Not for one clear change, even across several files, unless the user asks for Forkwing.
---

# Forkwing

Pick the lightest path. Size and risk decide, not the number of files.
Follow host and project rules. Keep local changes.

## Clear work: just do it

For a request that says what to build in code one session can hold. Most
work belongs here, also when Forkwing was called by name. Read no other Forkwing
file, write no plan and start no agents unless asked.

1. Read the affected code and its callers.
2. Change only what the task needs, with focused tests. For a bug, see the test fail
   first. For access, money or stored data, also test what must be refused and what
   must not change.
3. Run the tests of the area you touched, look at the diff once and report.

## Several separate tasks: share them out

For three or more tasks, or two long ones, that change different files and do not need
each other's result. On a local model, or without agents, do them yourself in turn.

1. Read all tasks and note `git status`. Run one small test to find a
   command that works. Put tasks together if they share a file, a database or a port,
   or if one changes a function that another one uses.
2. Start one agent per group in one single message, the longest first, up to ten, on this
   session's model. Start them in the foreground, in Claude Code with
   `run_in_background: false`: they still run side by side, their reports arrive together,
   and they can get permission to run tests. Send only this brief, filled in:

   > Do [path of the task, or its exact words]. Change only [paths]. Temporary files
   > go in [own folder]. Add focused tests. Run them only like this, as one plain
   > command: `python3 [full path of this skill's folder]/scripts/check.py --now "cd [folder] && [test command]"`
   > If it is refused, report "tests not run" and try no variants. Stop after three
   > failed repairs. Others share this checkout: do not commit, start agents or run
   > git stash, checkout, reset, restore or clean. Reply in five lines: files changed,
   > command and result, what is open. End with this line, with your real test command:
   > `NEXT, lead: check.py "cd [folder] && [test command]"`

   If they can only run in the background, they wake you. Set no timer, do not poll and
   check nothing until the last one has reported.
3. Put these last lines together into one call. It checks everything, so run no other
   tests before it and do not compare old and new code by hand:

   `python3 [this skill's folder]/scripts/check.py --allow [path] --allow [path] -- "cd [folder] && [test command]" "[next test command]"`

   Type it plainly, without variables, pipes or the sign =, or the host may refuse it.
   Keep each command to the tests around its change. The script runs them side by side
   and names the failures that the old code does not have. In the same turn read the
   diffs and look for missing tasks. Without Python, run the tests yourself.
4. If nothing new fails and nothing is missing, you are done: report, and test no more.
   Old failures are only reported. Send new ones, with output, back to the agent that made
   the change, all at once. After this one round check again, fix small leftovers and
   report the rest.

## Unclear request

Look in the code and documents first. Ask only when answers differ in access, data,
cost or behavior, all in one message. Otherwise choose the usual option and report it.

## Interrupted or long work

To continue, read any handoff note, then check `git status`, the diff
and the tests. Trust them over the note. If someone calls the work done, check every
requirement against the code before you build on it. If work will outlast this session, keep one
short note outside the commit: goal, done and how checked, open, decisions with
reasons, what failed. Replace old lines.

## Other cases

| Situation | Read in references/ |
|---|---|
| Dependent parts, each worth a session | planning.md |
| Hard to undo, or security and money without a clear specification | verification.md |
| A local model | local-models.md |
| Agents do not start, or a host setting is unclear | hosts/ |
| Moving from Superpowers or a similar workflow | migration.md |
| Optional helpers, only if installed | toolkit.md |

## Limits that always apply

- One task has one writer. At most two others may read or review for it.
- Use the host's edit tool. Never reword a refused command.
- Unknown permission means no. Never widen access, spending or data sharing.
- Agent reports are claims. Never report success with a missing or failed check.

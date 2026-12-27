---
name: forkwing
description: Use this skill when the user hands over several tickets, issues, bugs or tasks at once, wants work split between agents or interrupted work continued, or plans a risky change such as a data migration. Not for one clear change, even across several files, unless the user asks for Forkwing.
---

# Forkwing

Pick the lightest path. Size and risk decide, not the number of files. Follow host and
project rules. Keep local changes.

## Clear work: just do it

For a request that says what to build in code one session can hold. Most work belongs
here, also when Forkwing was called by name. Read no other Forkwing file, write no plan
and start no agents unless asked.

1. Read the affected code and its callers.
2. Change only what the task needs, with focused tests. For a bug, see the test fail
   first. For access, money or stored data, also test what must be refused and what must
   not change.
3. Run the tests of the area you touched, look at the diff once and report.

## Plain commands

A host refuses a command that it cannot read, and its text is lost. So, from the start:

- No `$` names, loops or `$( )`: `cat tickets/*`, not `for f in tickets/*`.
- No `NAME=value` before a command. For `check.py`:
  `--env NAME VALUE -- "[command]"`.
- No `python3 -c`, `node -e`, `<<` or `/tmp`: write throwaway code into a new project file
  with the edit tool, run it, delete it. Start the scripts here with plain
  `python3`. Quoted steps and tests for them are fine.

## Something people see

For a page, an app or a game, once your tests pass. Run this for a real visit: the main
path, one typical mistake, and the end.

`python3 [skill folder]/scripts/look.py index.html "click New" "fill Name = Ann" shot "press Enter"`

It uses computer and phone size, names faults and joins all pictures into
`.look/look.png`. Steps: `click`, `fill LABEL = VALUE`, `press KEY`, `hold KEY 900`,
`drag ONE to OTHER`, `choose LABEL = 3 pictures`, `reload`, `shot`; more in `--help`. Give
a file or `http://localhost` address and test data only: it answers all questions with OK.

Call it two or three times and write no own browser script: rules and numbers belong in
tests. Look at it like a picky user: what is hard to read, covered, empty, clumsy
or unclear? Does every button show what it did? Repair the worst in one go, look again and
stop. Without a browser, say that nobody saw it.

## Several tasks: share them out

For three or more tasks, or two long ones, in different files and independent of each
other. On a local model, or without agents, do them yourself in turn.

1. Read all tasks and note `git status`. Find a working test command with
   `python3 [skill folder]/scripts/check.py "cd [folder] && [one small test]"`.
   Put tasks together if they share a file, database or port, or if one changes a function
   that another uses.
2. In one message start one agent per group, the longest first, up to ten, on this
   session's model, in the foreground, in Claude Code with `run_in_background: false`.
   They still run side by side and can ask to run tests. Send only this:

   > First read [skill folder]/references/worker.md and follow it.
   > Task [number]: [path of the task, or its exact words]. Change only [paths].
   > Test command that works here: [command]

   If the user wants low cost, start all on the host's small model, in Claude Code
   with `model: "haiku"`, hard tasks too. Do on this session's model only what the check
   and the diffs show as not done.

   If they only run in the background, they wake you: no timer, no polling, no check
   before all report.
3. Make this your next call after the reports, with ten minutes. Do not test by hand
   first: that misses broken old tests.

   `python3 [skill folder]/scripts/check.py --all --allow [path] --allow [path]`

   It repeats every task's last command and last good test, runs other tests that use the
   changed files and names what fails only now. In the same turn read the diffs and look
   for missing tasks. Without agents, give the test commands instead of `--all`. Without
   Python, run the tests yourself.
4. If nothing new fails and nothing is missing, report and test no more. Only report old
   failures and related tests that did not run. For UNKNOWN, NOT RUN or a request for a
   test command, follow the reason and repeat that command. Send new failures, with
   output, to the agent that made the change, all at once. After this one round check
   again, fix small leftovers and report the rest.

## Unclear request

Look in the code and documents first. They show what is true today, not what the user
wants. A decision is open if the task leaves it out or contradicts itself, and the answer
changes access, data, cost or behavior. Do not choose for the user or build that part,
even with a note. Do everything else, then ask all open questions in one message: the
task, the choices and the one you suggest. Look for such decisions before you share tasks
out. Details that are harmless to change later are yours: take the usual option and report
it.

## Interrupted or long work

To continue, read any handoff note, then check `git status`, the diff and the tests, and
trust them over it. If someone calls the work done, check every requirement against the
code first. For work that outlasts the session keep a short note outside the commit: goal,
done and how checked, open, decisions with reasons, what failed. Replace old lines.

## Other cases

| Situation | Read in references/ |
|---|---|
| Dependent parts, each worth a session | planning.md |
| Hard to undo, or unspecified security or money | verification.md |
| A local model | local-models.md |
| Agents do not start, unclear host setting | hosts/ |
| Moving from Superpowers or similar | migration.md |
| Optional helpers, if installed | toolkit.md |

## Always

- One task has one writer. At most two others may read or review for it.
- Use the host's edit tool. Never reword a refused command.
- Unknown permission means no. Never widen access, spending or data sharing.
- Agent reports are claims. Never report success with a missing or failed check.
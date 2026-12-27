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

## Commands: plain from the start

A host lets a command run only if it can read what it does. With nobody there to say yes,
all others are lost, with everything you wrote in them. So from the first command on:

- No `$` names, no loops, no `$( )`: `cat tickets/*`, not `for f in tickets/*`.
- No `NAME=value` before a command. `check.py`, below, sets it: `--env NAME VALUE -- "[command]"`.
- Program code goes into a file: write it inside the project with the edit tool, run that
  file and delete it. No `python3 -c`, `node -e` or `<<`, and nothing in `/tmp`. The quoted
  steps and test commands of the scripts here are fine.

## Something people see: use it once like they will

For a page, an app or a game, before you report. Run this once your tests pass, with the
steps of a real visit: the main path, one mistake that people make, and the end.

`python3 [this skill's folder]/scripts/look.py index.html "click New" "fill Name = Ann" shot "press Enter"`

It does the steps on a computer and a phone, names faults and joins all pictures into
`.look/look.png`. Steps: `click`, `fill LABEL = VALUE`, `press KEY`, `hold KEY 900`,
`drag ONE to OTHER`, `choose LABEL = 3 pictures`, `wait 500`, `reload`, `shot`,
`js CODE`; `--help` has the rest. Give a file or a `http://localhost` address, with test
data only: every question of the page gets OK.

This is a look, not a second test suite, so it takes two or three calls in all. Test rules
and numbers in your tests, and write no own browser script. Open the picture and be a
picky user: what is hard to read, covered, empty, clumsy or unclear, and does every button
show what it did? Repair the worst in one go, look once more, and stop. If no browser
starts, say that nobody has seen the result.

## Several separate tasks: share them out

For three or more tasks, or two long ones, that change different files and do not need
each other's result. On a local model, or without agents, do them yourself in turn.

1. Read all tasks and note `git status`. Find a test command that works with
   `python3 [this skill's folder]/scripts/check.py "cd [folder] && [one small test]"`.
   Put tasks together if they share a file, a database or a port, or if one changes a
   function that another one uses.
2. Start one agent per group in one single message, the longest first, up to ten, on this
   session's model. Start them in the foreground, in Claude Code with
   `run_in_background: false`: they still run side by side, their reports arrive together,
   and they can get permission to run tests. The rules are in a file, so send only this:

   > First read [this skill's folder]/references/worker.md and follow it.
   > Task [number]: [path of the task, or its exact words]. Change only [paths].
   > Test command that works here: [command]

   If the user wants low cost, start all of them on the small, cheap model of the host, in
   Claude Code with `model: "haiku"`, hard tasks too. The check and your reading of the
   diffs show what it could not do. Do only that on this session's model.

   If they can only run in the background, they wake you. Set no timer, do not poll and
   check nothing until the last one has reported.
3. When the reports are in, make this your next call. Do not test the projects by hand
   first: that misses old tests that the changes broke. Allow it ten minutes.

   `python3 [this skill's folder]/scripts/check.py --all --allow [path] --allow [path]`

   It repeats the last command and the last good test of every task, also runs other tests
   that use the changed files, and names the failures that the old code does not have. In
   the same turn read the diffs and look for missing tasks. Without agents, give the test
   commands instead of `--all`. Without Python, run the tests yourself.
4. If nothing new fails and nothing is missing, you are done: report, and test no more.
   Only report old failures and related tests that did not run. For UNKNOWN, NOT RUN
   or a result that asks for a test command, follow the reason and repeat that one
   command. Send new failures, with output, back to the agent that made the change, all
   at once. After this one round check again, fix small leftovers and report the rest.

## Unclear request

Look in the code and documents first. They show what is true today, not what the user
wants. A decision is open if the task leaves it out or contradicts itself, and the answer
changes access, data, cost or behavior. Do not choose for the user and do not build that
part, even with a note. Do everything that does not depend on it. Then ask all open
questions in one message: the task, the choices and the one you suggest. Before sharing
out tasks, look for such decisions in each one. Details that the user can change later
without harm are yours: take the usual option and report it.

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

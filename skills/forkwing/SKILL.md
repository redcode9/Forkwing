---
name: forkwing
description: Use this skill when the user hands over several tickets, issues, bugs or tasks at once, wants work split between agents or interrupted work continued, or plans a risky change such as a data migration. Not for one clear change, even across several files, unless the user asks for Forkwing.
---

# Forkwing

Pick the lightest path. Size and risk decide, not the number of files. Follow host and
project rules. Keep local changes.

## Clear work: just do it

One task that fits one session, even when named. No plan or agents unless asked.
For a whole new program read `references/new-program.md`, else no other guide.

1. Read the code and callers.
2. Limit changes. See bug tests fail first. For access, money or stored data, test
   refusals and what must stay unchanged.
3. Run focused tests, read the diff once and report.

## Plain commands

A host refuses a command that it cannot read. So:

- No `$` names, loops or `$( )`: `cat tickets/*`, not `for f in tickets/*`.
- No `NAME=value` before a command. For `check.py`:
  `--env NAME VALUE -- "[command]"`.
- No `python3 -c`, `node -e`, `<<` or `/tmp`: write throwaway code into a new project file
  with the edit tool, run it, delete it. Start the scripts here with plain
  `python3`. Quoted steps and tests for them are fine.

## Something people see

For a page, an app or a game, once your tests pass. Make a real visit: the main
path, one typical mistake and the end.

`python3 [skill folder]/scripts/look.py index.html "click New" "fill Name = Ann" shot "press Enter"`

It uses computer and phone size. Open the picture it names in `.look/`.
Steps: `click`, `fill LABEL = VALUE`, `press KEY`, `hold KEY 900`,
`drag ONE to OTHER`, `choose LABEL = 3 pictures`, `reload`, `shot`; more in `--help`. Use only
local files or localhost and fake data. Add `--test-data` to confirm dialogs.

Visit two or three times. Write no browser script. Keep rules and numbers in tests.
Look at it like a picky user. What is hard to read, covered, empty or clumsy?
Does every button show what it did? Repair the worst in one go, look again, stop.
Without a browser, say that nobody saw it.

## Several tasks

If your model runs on this computer, do not start yet. Run this once and report what it prints:
`python3 [skill folder]/scripts/local.py run [pi, opencode, claude or codex] --tasks [their files or folder]`.

Else read all tasks. Do small ones yourself in order, however many. Without agents, do
them all so. If one changes what another uses, add and run one test
of both together. At the end run every test command once:
`python3 [skill folder]/scripts/check.py "[command]" "[command]"`.

Share out only long tasks: over ten lines of text each, or over an hour of human work.
Do so with two or more independent ones, even if you could do them: a small model is
cheaper.

1. Review existing changes with `git status` and the diff. Use `--allow` for approved
   install files like `.codex/hooks.json` and `AGENTS.md` or ask the user to commit them
   first. Find a test with `check.py "cd [folder] && [one small test]"`.
   Put tasks together if they share a file, database or port, or if one changes a function
   that another uses.
2. Use the host's small model, if you can choose it, for every worker unless told
   otherwise. Start one per group in one message, longest first, up to ten or the host's
   limit, foreground (`run_in_background: false` in Claude Code). Send:

   > First read [skill folder]/references/worker.md and follow it.
   > Task [number]: [path of the task, or its exact words]. Change only [paths].
   > Test command: [command].

   After two failed repairs in a row, take over that task.
3. Wait for all reports. Then run this in the foreground with a timeout of ten minutes. If a
   command still goes to the background, wait for its notice, never with `sleep`.

   `python3 [skill folder]/scripts/check.py --all --allow [path] --allow [path]`

   Even if tests pass, review all changed logic once (`git diff -U1 HEAD` plus new files). Trace suspect calls to real APIs and
   callers. Match every task number and command to the reports. If any are missing, save
   all again with `--task [number] "[command]"` and repeat `--all`. Outside Git, give all
   commands together without `--all` or `--allow`.
4. Report old failures. Read the Related lines even on exit 0.
   For UNKNOWN or NOT RUN, read the reason. Run missing tests if safe
   or report the gap. The lead fixes new failures and review findings, then retests together.
   A passing `--all` clears commands. Save them again before retesting.

## Unclear request

Code and documents show what is true today, not what the user wants. Look there first. A
decision is open if the task leaves it out or contradicts itself, and the answer changes
access, data, cost or behavior. Do not choose for the user or build that part, even with
a note. Do everything else, then ask all open questions in one message: the task, the
choices and the one you suggest. Look for them before you share tasks out. Harmless
details are yours: take the usual one, report it.

## Interrupted or long work

To continue, read any handoff note, then check `git status`, the diff and the tests, and
trust them over it. If someone calls it done, check every requirement against the
code first. For work that outlasts the session keep a short note outside the commit: goal,
done and how checked, open, decisions with reasons, what failed.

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

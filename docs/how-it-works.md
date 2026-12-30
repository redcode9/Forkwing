# How Forkwing works

Your coding agent reads a short page of instructions and gets three small tools. You keep talking to the same agent. Here we call it the lead.

```mermaid
flowchart TD
    A["You ask"] --> B{"How big is it?"}
    B -->|"One change"| C["The lead just does it"]
    B -->|"A whole program"| D["It thinks about the person who will use it, builds it and tries it like a clumsy user"]
    B -->|"Several tasks"| E["One agent for each group of tasks, all at the same time"]
    E --> F["One check of all changes together, with old tests that use the changed files"]
    F -->|"Something broke"| G["Back to the agent that broke it"]
    G --> F
    C --> H["Report: what changed, what was tested, what is open"]
    D --> H
    F -->|"Nothing new fails"| H
```

## The three tools

| Tool | What it does |
|---|---|
| `check.py` | Runs the tests of all agents again, on the finished work and, if something fails, on the code before. So it can say which failures are new. It also finds and runs old tests that use the changed files. |
| `check.py --gate` | When the lead tries to finish, it checks whether anyone tested the shared work together. It asks the lead to continue once if the check is missing, failed or out of date. |
| `look.py` | Opens a page, app or game in the sizes of a computer and a phone, clicks and types, shows pictures and names faults. With `print` it shows the pages that come out of a printer. |

They are plain Python files without other packages. You can read them in `skills/forkwing/scripts`.

Claude Code calls the gate from the skill. OpenCode 2.7 and Pi 1.11 use an [optional project file](install.md#ask-once-for-the-last-check). It can run even when you did not name Forkwing. OpenCode ran it without asking in our command line test.

The Codex gate is opt-in. Each user must trust the hook in `/hooks`. In our [test](compatibility.md#one-more-turn), Codex 0.180.0 stopped once for an unfinished list. The reminder gives the script path from the agent's working folder.

The gate reads reports from this checkout and session for twelve hours. It runs no tests.
Without Python, Git or a session ID it stays quiet. A lead that tries to stop again
in the same turn can finish. Other checkouts are invisible. Changes outside Python,
JavaScript and Go can still cause reminders after a wider test. Pi needs an extension
to share tasks. [What we tested](compatibility.md#one-more-turn)

The first test command prints a short session code when the host supplies an ID.
Give workers that `--session` option with `--task`, since a worker can have its own ID.
The lead runs `--all` in the original session. After a restart with a different ID,
give the test commands again. A launcher for one session can set `FORKWING_SESSION_ID`
for both commands and hooks. This overrides host IDs. Never reuse it across sessions.

## Read the first word of check.py

| First word | Exit | Meaning |
|---|---|---|
| `CLEAN` | 0 | No new failures in the requested checks or the related tests found. Read any old failures. |
| `OK` | 0 | Only the requested scope passed, for example `--task`, `--alone` or a check without a base commit. |
| `INCOMPLETE` | 3 | A skip is new or unexplained, or some related files did not finish. Check the list before running them. Some use real services. |
| `INCOMPLETE` | 1 | A task command is missing, a command did not run, a result is unknown or the search failed. |
| `PROBLEMS` | 1 | A task failed, a failure is new or a file is outside `--allow`. The report also lists gaps. |

Run `--all` again after a repair, even after a clean check. It repeats the
last round in the same session, temporary folder and base. A new `--task`
after a clean check starts a new round. Exit 2 means bad arguments.
Only `--gate` uses 2 for a reminder. A clean check cannot show that every requirement
has a test. Read the changes too.

Workers save commands in their temporary folder. Git keeps a separate list of
tasks for this checkout, session and base. If a command or its outcome is missing,
repeat that `--task` in the lead's environment and run `--all` again. A reminder
does not close the round. If Git cannot store the shared list, `--all` reports
`INCOMPLETE`. Give the commands together instead. Without Git, use the same folder
and temporary directory for every command. There is no shared list or base comparison.

Each installation records the hashes of its files, including the gate and any
hint. The checker compares them before and after the commands. Edits and deletions
count against `--allow`, even when Git ignores the file.

## When a check is incomplete

If the same test fails twice, Forkwing compares error messages and exit codes.
For pytest the exception, message, source file and phase must match.
The phases are setup, the test itself and teardown. A missing file or
phase leaves the comparison UNKNOWN. Line numbers, captured output,
warnings and temporary IDs can change between runs.
Forkwing ignores dates in errors because run times change, so it can miss
a change to an invoice date.

When both runs name tests, Forkwing checks that each test from the base
ran again, including failures and each parameter value.

If a change splits or renames a Python test, the lead must repeat the line
`removed or renamed tests, look at them` even on CLEAN. Review the diff.
The checker needs a passing result for each new test name in the edited file.
Use `python3 -m unittest -v` to show the names. The checker cannot tell whether
the replacements cover the old behavior. Deleting the file or losing a test
without a passing replacement leaves the check open.

For Python and JavaScript it looks for imports, callers, changed names and
data file names, including untracked files. It tries the closest matches first.
The runner must show that a test ran in each named or related file.
Forkwing retries files missing from a batch report one at a time.
If pytest leaves out every test in a file, the check stays `INCOMPLETE`.
It names the file and gives the count. If some tests ran in each file,
the result can be `CLEAN`. It still says how many tests the settings left out.

A wrapper or a command that stops early can hide a second failure in
the same file. Forkwing retries the file directly or reports the gap.
Repeat the original command without the stop flag to finish the whole suite.

Related tests share 60 seconds on each version by default.
Use `--related-seconds` to change this.
The default limit is 40 files per project or 40 Go packages per module.
If either limit leaves work unfinished, read `skipped.txt` in the logs,
then copy the command printed by the checker. For a joint check it looks like this.

```sh
python3 check.py --full-related --all
```

This repeats the check without either limit. Each command still has its own
`--timeout`. Tests that may use real services still need review.

Forkwing lists integration targets, support files where pytest collected no
tests and suites that failed to import on both versions outside the unit run.
This only applies to files found by the search. Edited or requested tests
still need results. A skip stays open unless pytest reports the same test
names and reasons on the base and other tests ran in the file. The checker
prints those skips separately. Run other suites with their own commands.

## Tests behind a wrapper

For wrappers such as `npm test` or `make test`, tell Forkwing how to run other tests.
If the project uses Node's test runner, use `python3 check.py --runner node "npm test"`.
For example, if they run with `python3 -m unittest`, use this command.

```sh
python3 check.py --runner unittest "make test"
```

The wrapper runs as given. Forkwing calls the named runner directly for related files.
Naming a changed test file in a wrapper command does not prove its tests ran.
It does not copy options from the wrapper. Set any needed variables with `--env`.
With `--task`, the choice stays with that task for `--all`.
Use `--help` for the list of runners. If you do not know which works, leave it out.

## Go

Run `check.py "go test -json ./cart"` inside the changed module.
For a wrapper, use `check.py --runner go ".bench/test ./cart"`.
Forkwing uses `go list` to find changed packages and their callers, including imports
in tests. If a package disappears, it looks up its callers on the base commit.
It uses the installed SDK and local dependencies.
It keeps `-short` and a positive `-count=N` from a direct
command. The default for extra tests is `-count=1`.
If a folder or a test file has a name like `integration`, run that package by hand.

Use `go test -json` even for a wrapper. Plain output can hide skipped tests.
Forkwing counts skips it sees with `-v` but needs JSON for a complete check.
A complete cached report can show which tests ran. A package summary alone cannot.
Forkwing compares each repeat with the same repeat on the base.
A crash, a time limit or an incomplete report leaves the result open. If Go is
missing, options conflict or `GOFLAGS` may filter tests, Forkwing says
`Go not checked`, exits 1 and keeps the tasks for another `--all`.

## Which model does the work?

Your session's model starts unless you ask for low cost. Then the host's small model
starts each task. A worker hands its task back after two failed repairs in a row.
The lead checks all changes together and reads the diff. At low cost the lead
repairs new failures from this check. Otherwise workers get one more try.

For a local record, `check.py --all --model small` counts first checks in
`.git/forkwing-models.json`. Use `--missed 3` if review found task 3 incomplete.
If only a caller breaks, the model gets one failure and no passes. With several tasks,
the check cannot tell which one broke the caller. Uncertain results and later repairs
count neither way.

## What it does not do

It has no server and needs no key. It gives your agent no new permission, and it cannot make a very small model good at coding.

[Install](install.md) · [Supported agents](compatibility.md) · [All tests](README.md)

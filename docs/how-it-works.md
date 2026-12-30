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

The gate looks for task reports and the last joint check in this checkout from the past twelve hours. With no shared work it says nothing. It also stays quiet without Python or Git. It runs no tests. It gives the lead the reason to keep working or explain what failed. If the lead tries to finish again in the same turn, the host lets it finish.

**Limits of the gate.** Another session in the same checkout can get the reminder. Work in a different checkout is invisible. New files outside Python, JavaScript and Go can trigger a reminder even if a wider test covered them. Pi needs an extension to share work between agents. [What we tested](compatibility.md#one-more-turn)

## When a check is incomplete

If the same test fails twice, Forkwing compares the full error messages.
If they differ, it shows both and says UNKNOWN. A passing Python test file
can still lose tests. Forkwing lists missing test names for review. It cannot
tell whether a replacement checks the same thing.

For Python and JavaScript it looks for imports, callers, changed names and
data file names. It tries the closest matches first. By default related tests
share 60 seconds on each version. Use `--related-seconds` to change this.
Read `skipped.txt` in the logs for the full list of files left out.

## Tests behind a wrapper

If `make test` runs only part of the suite, tell Forkwing how to run other tests.
For example, if they run with `python3 -m unittest`, use this command.

```sh
python3 check.py --runner unittest "make test"
```

The wrapper runs as given. Forkwing calls the named runner directly for related files.
It does not copy options from the wrapper. Set any needed variables with `--env`.
With `--task`, the choice stays with that task for `--all`.
Use `--help` for the list of runners. If you do not know which works, leave it out.

## Go

Run `check.py "go test -json ./cart"` inside the changed module.
For a wrapper, use `check.py --runner go ".bench/test ./cart"`.
Forkwing uses `go list` to find changed packages and their callers, including imports
in tests. If a package disappears, it looks up its callers on the base commit.
It runs up to 40 more packages per module with the installed SDK and local
dependencies. It keeps `-short` and a positive `-count=N` from a direct
command. The default for extra tests is `-count=1`.
If a folder or a test file has a name like `integration`, run that package by hand.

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

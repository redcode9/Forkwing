# How Forkwing works

Your coding agent reads a short page of instructions and gets three small tools. You keep talking to the same agent. Here we call it the lead.

```mermaid
flowchart TD
    A["You ask"] --> B{"How big is it?"}
    B -->|"One change"| C["The lead just does it"]
    B -->|"A whole program"| D["It thinks about the person who will use it, builds it and tries it like a clumsy user"]
    B -->|"Small tasks"| C2["The lead does them one after the other"]
    B -->|"Long tasks"| E["One agent with a small model for each group of tasks, all at the same time"]
    C2 --> F
    E --> F["One check of all changes together, with old tests that use the changed files"]
    F -->|"Something broke"| G["The lead repairs it"]
    G --> F
    C --> H["Report: what changed, what was tested, what is open"]
    D --> H
    F -->|"Nothing new fails"| H
```

## The three tools

| Tool | What it does |
|---|---|
| `check.py` | Runs the tests of all agents again, on the finished work and, if something fails, on the code before. So it can say which failures are new. It also finds and runs old tests that use the changed files. |
| `check.py --gate` | When the lead tries to finish, it can ask once for a missing, failed or stale check. It cannot tell whether the check covered every task. |
| `look.py` | Opens a page, app or game in the sizes of a computer and a phone, clicks and types, shows pictures and names faults. With `print` it shows the pages that come out of a printer. |

They are plain Python files without other packages. You can read them in `skills/forkwing/scripts`.

Claude Code calls the gate from the skill. OpenCode 2.7 and Pi 1.11 use an [optional project file](install.md#ask-once-for-the-last-check). It can run even when you did not name Forkwing. OpenCode ran it without asking in our command line test.

The Codex gate is opt-in. Each user must trust the hook in `/hooks`. In our [test](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#one-more-turn), Codex 0.180.0 stopped once for an unfinished list. The reminder gives the script path from the agent's working folder.

The gate looks for reports from the last twelve hours in this Git checkout.
**One passing command can clear every task reminder.** We saved two tasks,
one failing. Running just the passing test without `--task` cleared both
reminders. The gate exited 0, but `--all` still failed. Before finishing,
run `--all` and match every task number to its command and result.

**Another session in the same checkout can get your reminder.** Use separate
checkouts for unrelated work. Without Git or Python the gate stays quiet.
It runs no tests. After one reminder the lead can finish. Pi needs an extension
to share tasks. [What we tested](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#one-more-turn)

## Read the test report

Check each command, the lines that start with `Related` and the final `Result`.
An exit code of 0 can still leave tests unchecked.

| Command result | What to do |
|---|---|
| `OK` | Read the test count. A command that hides output can pass with `test count unknown`. |
| `FAIL` | A worker's command failed. The worker sees the end of the output. |
| `NEW FAIL` | Read the error and repair the change. |
| `OLD FAIL` | The failure also appeared on the base. Report it. |
| `UNKNOWN` | The checker could not tell whether the failure was new. Compare the logs. |
| `NOT RUN` | Check for a timeout, a command that could not start or a filter that matched no tests. |

Exit 1 means a problem, such as a new failure, an unknown result or a path
outside `--allow`. Exit 2 means bad arguments. The gate uses 2 for a reminder.

### Repeat the tests together

In a Git checkout, workers run `check.py --task 1 "python3 -m unittest test_prices"` with their
own task number and command. The lead runs `check.py --all`. A quick command
can leave a previous passing test on the list too. Check the task numbers.
Commands share a temporary folder, checkout and base commit. A worker with
a different temporary folder can be missing. Two lists can mix in one checkout.

If a task is missing, save the commands again with `--task` for every task
and repeat `--all`. A successful `--all` clears the saved commands.
Without Git, give all the commands together. For example, run
`python3 check.py "python3 -m unittest test_prices" "python3 -m unittest test_cart"`.

### Which tests can it miss?

With Git, the checker looks for Python and JavaScript tests that use the
changed files, directly or through one other file. Use a command such as
`python3 -m unittest test_prices` that names the test. The checker can assume
a command like `make test` covers the whole folder. Filters and early stops
can hide failures. Run the full suite when you need that assurance.

The search runs up to 40 related files per project. Related tests share
60 seconds on the changed code. Read `Related, not run` and
`Related, not finished in time` even if the final line says
`Result: nothing new fails`. Review the files first. Some need real services.
Run missing tests directly with the project's test command.

A related test can fail on both versions for different reasons. Check the
logs when the report says `Failed before too, maybe for another reason`.
A changed exit code alone can also go unnoticed.

`--allow` checks the Git changes at the start. Review existing changes first.
For a fresh Codex install with `--gate --hint`, add `--allow .codex/hooks.json`
and `--allow AGENTS.md` if you approve both files. Otherwise they can fail
the check even when tests pass. Ignored untracked files and the checker's own untracked
skill files stay out. Review the diff again after tests.

## Which model does the work?

Your session's model does small tasks itself, however many there are. A task is long if its
text has more than ten lines or a person would need over an hour. Two or more independent long
tasks are shared out. The host's small model starts each one, unless you ask for another. A worker
hands its task back after two failed repairs in a row. The lead checks all changes together,
reads the changed logic and repairs what is wrong.

With a model on your own computer no agents share the list. `steps.py` starts a fresh session for each task, runs the tests, lets the model repair once what fails and compares the result with each sentence of the task. What still fails the tests is taken back and saved as a patch in `.git/forkwing`. [Set it up](install.md#run-with-a-local-model)

The optional [model comparison](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/model-choice.md) is still available.
The guide does not use it to assign work.

## What it does not do

The skill gives your agent no new permissions. The [local programs](install.md#run-with-a-local-model) require a running model server.

[Install](install.md) · [Supported agents](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md) · [Test results](results.md)

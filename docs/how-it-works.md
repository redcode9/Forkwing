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

The experimental Codex hook checks that the current directory and the Stop event belong to the checkout where you installed it. In our [first trusted run](compatibility.md#one-more-turn), Codex 0.180.0 finished with the list still open. We fixed a fault in the test sandbox. A trusted repeat is still due.

The gate looks for task reports and the last joint check in this checkout from the past twelve hours. With no shared work it says nothing. It also stays quiet without Python or Git. It runs no tests. It gives the lead the reason to keep working or explain what failed. If the lead tries to finish again in the same turn, the host lets it finish.

**Limits of the gate.** Another session in the same checkout can get the reminder. Work in a different checkout is invisible. New files outside Python and JavaScript can trigger a reminder even if a wider test covered them. Pi needs an extension to share work between agents. [What we tested](compatibility.md#one-more-turn)

## Which model does the work?

Your own model, unless you ask for low cost. Then `check.py --pick` names the one to start with. It compares price and time, and how many tasks each model finished at the first check **in your project**. A small model starts as long as that pays, and your strong model reads and repairs its work. If the small one fails too often in your project, the choice moves to a stronger one. The counts stay in your `.git` folder. [The formula and its limits](tests/model-choice.md)

```text
$ check.py --pick haiku opus
haiku: 1 of 8 tasks passed the first complete check here
opus: no result in this project yet
Start with opus.
```

## What it does not do

It has no server and needs no key. It gives your agent no new permission, and it cannot make a very small model good at coding.

[Install](install.md) · [Supported agents](compatibility.md) · [All tests](README.md)

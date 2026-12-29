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
| `check.py --gate` | In Claude Code it runs when the agent wants to finish. It acts only after tasks were shared out, for up to twelve hours. If nobody checked all changes together, if code changed after the check or if the check failed, the agent has to go on or say so. It stops the agent once, so nobody gets stuck. |
| `look.py` | Opens a page, app or game in the sizes of a computer and a phone, clicks and types, shows pictures and names faults. With `print` it shows the pages that come out of a printer. |

They are plain Python files without other packages. You can read them in `skills/forkwing/scripts`.

**Limits of the gate.** Only Claude Code calls it by itself. It does not see tasks that were tested in another working copy. If you add files that are neither Python nor JavaScript after a check, it asks once more, also when a wider test covered them.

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

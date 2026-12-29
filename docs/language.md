# Why Markdown and Python, and not Rust?

Decision of 23 December 2026: the skill stays Markdown, and its helpers stay Python from the standard library. The installer stays a small Node program, because it is started by `npx`.

## What we measured

One MacBook, 30 or more starts per program, in alternating order. The computer was busy with other work, so compare the rows and do not read them as absolute speeds.

| Process start | Median |
|---|---:|
| Rust, empty program | 5 ms |
| `git --version` | 17 ms |
| Python 3.11 without site packages (`-S`) | 21 ms |
| Node 20, empty program | 26 ms |
| Python 3.11 | 29 ms |

| The same file scan | Median |
|---|---:|
| Rust, 8 threads | 730 ms |
| Rust, 1 thread | 1,423 ms |
| Python 3.11 | 1,509 ms |
| Node 20 | 1,531 ms |

In the twelve sessions of our [ten-ticket check](tests/backlog-check.md) no Forkwing helper ran at all. Nearly all the time went to the model, the subagents and the tests of the project. A rewrite would have saved nothing there. Many of our slower helpers mostly wait for Git, which a new language does not change.

A Rust program would also need one signed binary per system. Users could no longer read the code before they run it.

[Rattle](https://github.com/anthropics/rattle) is a research preview for x86-64 Linux. Its authors say it is not maintained and not for production, so we cannot build on it.

## When we would change our mind

If a helper takes at least 5% of the time of real sessions, measured in pairs with and without it, we test a Rust version of that helper.

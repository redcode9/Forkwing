# What comes next

Forkwing grows by tests. An idea gets rules first, then a test, and it stays only if it passes. We publish the ideas that failed too, see [what we tried](README.md#what-we-tried-and-learned).

## We want to know

- **Does somebody else get the same numbers?** All sessions so far are ours. The [public tickets](tests/public-check.md) and the programs that run them are here, so anybody can repeat them.
- **Does the low-cost way hold in other projects?** We [measured it](tests/small-first.md) on tickets from one project.
- **Does it work as well in Codex, OpenCode and Pi as in Claude Code?** We [tried them](compatibility.md), but nearly all paid tests ran in Claude Code.
- **How small may a local model be?** The [first one that we tested](tests/local-hardware.md) on a Mac with 16 GB solves small tasks only.

## We want to build

- Ten tickets at once in Codex, where only a few agents may work side by side.
- A stop for unfinished work in Codex and OpenCode, like the one in Claude Code.
- A stable format for plans and results, so that version 2 can promise not to break them.

Something missing? [Open an issue](https://github.com/redcode9/Forkwing/issues). Older plans are in the [backlog](older/backlog.md), and every release is in the [release log](older/release-log.md).

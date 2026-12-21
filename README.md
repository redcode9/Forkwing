![Forkwing — Model-aware orchestration for coding agents](docs/assets/forkwing.png)

# Forkwing

**Give your coding agent a task. Let it decide when to ask for help.**

A typo stays with one agent. A CSV export can split across the API and dashboard once both sides agree on the columns and permissions. The lead checks the combined change before reporting success.

[How it works](docs/how-it-works.md) · [Results](docs/results.md) · [Host support](docs/compatibility.md) · [Roadmap](docs/roadmap.md)

## Try it in Codex

Run from your project directory with Node.js 20+ and Git.

```sh
npx redcode9/Forkwing#v1.0.0 install
```

For Claude Code or OpenCode, add `--agent claude-code` or `--agent opencode`.
[Skills CLI and offline installation](docs/install.md).

Open that project in Codex and ask:

> $forkwing Add CSV export to orders. Keep permissions intact and test denied access.

The skill works on its own. The optional **Python 3.11+** helper checks plans, prepares focused assignments and filters test logs. It uses the standard library and runs locally.

## What we measured

| Synthetic example | Before | After | Fewer bytes |
|---|---:|---:|---:|
| Full task state → one worker assignment | 1,558 B | 860 B | 44.8% |
| Test log → failure preview | 17,072 B | 4,081 B | 76.1% |

These examples measure message size. Token costs and comparative performance against Superpowers and Oh My OpenAgent remain unmeasured.

[**Download v1.0.0**](https://github.com/redcode9/Forkwing/releases/tag/v1.0.0) · [Setup and removal](docs/how-it-works.md#remove-the-skill) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Created by [redcode9](https://github.com/redcode9) · [Attribution](NOTICE)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=flat&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

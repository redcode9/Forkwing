<img src="docs/assets/forkwing.png" alt="Forkwing" width="240">

# Forkwing

Forkwing is a skill that helps coding agents decide **when to work alone and when to split a change**. The lead agent assigns each worker a narrow task, checks for overlapping edits and tests the combined result.

Your coding agent supplies the models, tools and permissions. Forkwing needs no separate API key.

## Try it in Codex

From your project directory, run the [npm installer](https://www.npmjs.com/package/forkwing) with Node.js 20+.

```sh
npx forkwing@latest
```

This installs the skill in `.agents/skills/forkwing` and leaves existing files alone. Open the project in Codex and ask for a change.

> $forkwing Add a CSV export to the orders dashboard. Only admins may download it. Test both an admin and a regular user.

![The orders export splits into API and dashboard work, then rejoins for permission tests.](docs/assets/orders.png)

1. **Agree on the contract.** Define the CSV columns and who can download the file.
2. **Choose who edits what.** With permission and isolated workspaces, one worker can build the endpoint while another adds the button. Otherwise the lead keeps the edits sequential.
3. **Check the result.** Download as an admin, then call the endpoint directly as a regular user. Hiding the button alone would leave the data exposed.

For a typo, the lead edits the file and runs a focused check. No worker is needed.

## Use another host

| Host | Install in the project | Verified locally |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | Plugin recognition |
| OpenCode | `npx forkwing@latest --agent opencode` | Project discovery on 1.19.6 |

[Host support](docs/compatibility.md) · [Offline install and removal](docs/install.md) · [Download v1.0.0](https://github.com/redcode9/Forkwing/releases/tag/v1.0.0)

## What changes between models?

The lead can vary instruction detail using evidence from comparable tasks. Unknown or conflicting model reports fall back to generic guidance. A model name alone never earns a lighter review.

The optional Python 3.11+ helper checks plans, prepares assignments and extracts failures from test logs. [Try the CSV example locally](docs/how-it-works.md#see-the-decision-locally) without starting a model.

## What we measured

| Local example | Before | After | Fewer bytes |
|---|---:|---:|---:|
| Full task state → one worker assignment | 1,558 B | 860 B | 44.8% |
| Test log → failure preview | 17,072 B | 4,081 B | 76.1% |

These synthetic examples measure UTF-8 bytes. Token savings and comparative performance against Superpowers and Oh My OpenAgent remain unmeasured.

[Reproduce the results](docs/results.md) · [Native worker exercise](docs/validation.md) · [Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · Created by [redcode9](https://github.com/redcode9)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=flat&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

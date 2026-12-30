**Forkwing** splits tickets among coding agents and tests their changes together.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/hero.svg" width="560" alt="Six tickets go to five agents. Two share a file. A test catches an open order download. All nine pass after repair."></p>

**Install for Codex** `npx forkwing@latest`<br>
**Remove** `npx forkwing --remove`<br>
[Claude Code, OpenCode and Pi](#install)

## What you get

<!-- PRICE -->
### Half the price in an experiment

With an experimental checker and a low-cost request, Forkwing solved **19 for $2.72** on [20 known Ansible tickets](docs/tests/public-check.md). No other tests broke. Claude Code alone solved 19 for $5.52. We ran each list once. We’re retesting the cost.

<p align="center"><a href="docs/assets/public.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/public.svg" width="640" alt="20 known tickets. The low-cost run used an experimental checker. Forkwing asked for low cost $2.72 with 19 of 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing without that wish $6.04 with 19. mattpocock/skills $9.08 with 20."></a></p>

<!-- /PRICE -->

To start each task with a small model, add this line.

> Keep the cost of this work as low as you can, but the results must not get worse.

Your lead checks and repairs their work. Otherwise workers use your model.

### The price looks right. The cart breaks.

Change `4.5` to `4.50 EUR`. The price test passes. The cart can’t add text.

<p align="center"><a href="docs/assets/cart.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/cart.svg" width="640" alt="Scripted replay. The price passes. Forkwing finds a TypeError in test_cart.py. A retry runs zero tests. Forkwing prints Result: 1 NOT RUN."></a></p>

After a fix, a typo selects zero tests. Python says `Ran 0 tests` and `OK`. Forkwing says `Result: 1 NOT RUN`. Hidden output can give `OK` with `test count unknown`. [Replay it](docs/assets/replay.md#the-old-test-and-the-empty-run)

Forkwing follows callers in Python and JavaScript. In [our shop examples](docs/tests/check-patches.md) it caught **20 of 30 broken changes** with 0 false alarms on 30 clean ones. It missed eight of ten Go faults.

### A whole program from a request

Tell your agent who needs the program. It tries their task. Does “no onion” reach the kitchen?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

In a blind test, two AI testers preferred Forkwing’s programs to Claude Code’s **17 times out of 24** on [12 requests](docs/tests/new-programs.md#third-try-passed). We tested [today’s guide](docs/tests/whole-wish.md) only against the guide used there. We haven’t compared it with Claude Code alone.

## See the page at phone size

At phone size, a family tree showed `[object HTMLLabelElement]` instead of a question.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A repair replaces object HTMLLabelElement with the missing question."></picture></p>

[Watch the repair](docs/assets/replay.md#the-films). Browser checks require a working sandbox.

## One reminder for a missing, failed or stale check

A passing command can clear reminders for failing tasks. Run `--all` and check every task number.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="640" alt="An agent tries to finish. The gate asks for a joint check. It opens after the tests pass."></p>

Claude Code includes the [reminder](docs/install.md#ask-once-for-the-last-check). Disable with `--no-gate`. Elsewhere, use `--gate`.

## Run Qwen or another local model

Start a model that can use tools. Run `npx forkwing --local pi`. [Other hosts](docs/install.md#run-with-a-local-model) accept `opencode`, `claude` or `codex` in place of `pi`.

The relay shares file names and test commands, requests a thinking limit and retries a looping reply once. It can flag missing edits or tests.

<p align="center"><a href="docs/assets/local.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/local.svg" width="640" alt="Illustration. The local model stops without an edit. With the relay it edits cart.py and tests the total."></a></p>

The relay stays local and leaves settings alone. Servers, plugins and commands can go online.

<!-- LOCAL -->
We are measuring how much it helps.
<!-- /LOCAL -->

## When you will not notice a difference

- **One small change with a strong model?** Just ask your agent.
- With different task assignments on the same tickets, two low-cost runs solved 20 for $5.68 and 19 for $1.77.
- Without the low-cost request, Forkwing [cost 9% more](docs/tests/public-check.md) than Claude Code alone. Both solved 19 of 20 tickets.
- On [the first five programs](docs/tests/showcase.md) and [the repeat](docs/tests/five-again.md), testers preferred Claude Code alone more often.
- Our [small local model test](docs/tests/local-hardware.md) found no gain. It didn’t test this relay.
- [Ansible replay](docs/tests/check-patches.md#last-linux-replay) with the 40-file limit removed. Forkwing caught 6/7 faults, skipped tests and raised no alarms on seven clean patches.

## Install

Use [Node.js](https://nodejs.org/en/download) 20+ in your project.

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest --agent pi` | `.agents/skills/forkwing/SKILL.md` |

Reopen the project. Start with `$forkwing` (Codex), `/forkwing` (Claude Code), `@forkwing` (OpenCode) or `/skill:forkwing` (Pi). Pi needs project trust and an extension to share tasks.

Use Python 3.9+ on macOS or Linux, Git for comparisons and a Chrome-based browser for pages.

Codex `--hint` adds a line to `AGENTS.md`. Add `--remove` to uninstall. Edited files and logs stay.

[Install guide](docs/install.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [Agent instructions](skills/forkwing/SKILL.md) · [All results](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache License 2.0](LICENSE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

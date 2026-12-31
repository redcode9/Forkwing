<h1 align="center">Forkwing</h1>
<h3 align="center">Stop feeding your coding agent one ticket at a time.<br>Give it the whole list.</h3>

<div align="center">

[![npm version](https://img.shields.io/npm/v/forkwing?label=npm&color=93c122)](https://www.npmjs.com/package/forkwing) [![Tests](https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&label=tests)](https://github.com/redcode9/Forkwing/actions) [![Node.js 20 or newer](https://img.shields.io/badge/Node.js-20%2B-5fa04e?logo=nodedotjs&logoColor=white)](https://nodejs.org/en/download) [![Python 3.9 or newer](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/downloads/) [![Apache License 2.0](https://img.shields.io/badge/license-Apache%202.0-1b1830)](LICENSE) [![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

</div>

Forkwing splits your tickets among several agents. They work at the same time, each on its own files. Then it tests all their changes together and sends mistakes back for repair.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/hero.svg" width="700" alt="Scripted replay. Six tickets go to five agents. Two tickets for one file share an agent. The combined test finds that anyone can download the orders. The same agent repairs it and all nine tests pass."></p>

- **It can cost less than half.** We gave it 20 known Ansible tickets and asked for low cost. It solved [all 20 for $2.08](docs/tests/public-check.md). Claude Code alone solved 19 for $5.52.
- **It finds what else broke.** It also runs older tests that use the changed code.
- **It works in the agent you have.** Use it in Claude Code, Codex, OpenCode or Pi. It is free, and one command removes it.

Try it in your project. This is the command for Claude Code. [Other agents](#install)

```sh
npx forkwing@latest --agent claude-code
```

Then type `/forkwing` and paste your list.

## What you get

### Half the price of Claude Code alone on 20 known Ansible tickets

With the low-cost request, Forkwing solved [**20 for $2.08**](docs/tests/public-check.md). The ticket tests found no new failures. Claude Code alone solved 19 for $5.52. We ran each list once per configuration.

<p align="center"><a href="docs/assets/public.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/2c060f8655e06a1046d824412a9261b43606b7455dd2f277b4b53c5cbd9e14ac/docs/assets/public.svg" width="640" alt="20 known Ansible tickets. Forkwing (low-cost request) $2.08 with 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing (default settings) $6.04 with 19. mattpocock/skills $9.08 with 20."></a></p>

Add this line to start each task with a small model.

> Keep the cost of this work as low as you can, but the results must not get worse.

Your main agent checks and fixes the work. By default, workers use your model.

### The price looks right. The cart breaks.

Change `4.5` to `4.50 EUR`. The price test passes. The cart can’t add text.

<p align="center"><a href="docs/assets/cart.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/2c060f8655e06a1046d824412a9261b43606b7455dd2f277b4b53c5cbd9e14ac/docs/assets/cart.svg" width="640" alt="Scripted replay. The price passes. Forkwing finds a TypeError in test_cart.py. A retry runs zero tests. Forkwing prints Result: 1 NOT RUN."></a></p>

After a fix, a typo selects zero tests. Python says `Ran 0 tests` and `OK`. Forkwing says `Result: 1 NOT RUN`. Hidden output can give `OK` with `test count unknown`. [Replay it](docs/assets/replay.md#the-old-test-and-the-empty-run)

Forkwing follows callers in Python and JavaScript. In [our shop examples](docs/tests/check-patches.md) it caught **20 of 30 broken changes** with 0 false alarms on 30 clean ones. It missed eight of ten Go faults.

### Build a whole program

Your agent tries the program as a user would. Does “no onion” reach the kitchen?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

In a blind test on [12 requests](docs/tests/new-programs.md#third-try-passed), two AI testers preferred Forkwing’s programs to Claude Code’s **17 times out of 24**. We’ve compared [today’s guide](docs/tests/whole-wish.md) only with that earlier guide, never with Claude Code alone.

## Check the phone layout

At phone width, a family tree showed `[object HTMLLabelElement]` instead of a question.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A repair replaces object HTMLLabelElement with the missing question."></picture></p>

[Watch the repair](docs/assets/replay.md#the-films). Browser checks require a working sandbox.

## One reminder before your agent finishes

Forkwing can remind your agent to test all changes together if it skipped that step, the tests failed or the code changed afterward.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="640" alt="Forkwing asks the agent to test all changes together. The tests pass and the agent finishes."></p>

Claude Code includes the [reminder](docs/install.md#ask-once-for-the-last-check). Install with `--no-gate` to disable it. In Codex, OpenCode 2 and Pi, install with `--gate` to enable it.

One passing command can silence reminders for failed tasks. Have your agent run `check.py --all` and verify each task number and result.

## Try a local model (experimental)

Start a model that can use tools. Run `npx forkwing --local pi` or [replace `pi`](docs/install.md#run-with-a-local-model) with `opencode`, `claude` or `codex`.

The relay shares file names, excerpts from files you name and a test command. It requests a thinking limit and retries a looping reply once. It can flag missing edits or tests.

The relay stays local and leaves settings alone. Servers, plugins and commands can go online.

**Experimental. We have not shown that it helps.** We ran [known development tasks](docs/tests/local-relay.md) in five agents, with and without the relay. Each run is one task in one agent.

| | With the relay | Agent alone |
|---|---|---|
| Ornith, runs solved | 19 of 40 | 17 of 40 |
| Ornith, runs that broke working code | **4** | 0 |
| Qwen4, runs solved | 15 of 15 | 15 of 15 |

Ornith solved 16 pairs both ways. The median of their 16 time ratios was 23% lower with the relay. For the two pairs in Claude Code it was 12% higher. The two extra solves could be luck. Both ways left passing files in 19 sessions, but Claude Code alone ran out of time in two of them.

Qwen4 tried three easy tasks with an earlier version of the relay. Overall the time hardly changed, and Claude Code took longer. Commit your work before you try it.

## When you will not notice a difference

- For one small change with a strong model, just ask your agent.
- Without the low-cost request, Forkwing [cost 9% more](docs/tests/public-check.md) than Claude Code alone and both solved 19 of 20.
- [Other low-cost setups](docs/tests/public-check.md#result) on the same tickets ranged from $1.77 with 19 solved to $5.68 with 20 solved.
- We’d seen all 20 tickets before this test.
- On [the first five programs](docs/tests/showcase.md) and [the repeat](docs/tests/five-again.md), testers preferred Claude Code alone more often.
- An earlier [test on a 16 GB Mac](docs/tests/local-hardware.md) without this relay found no gain for a small local model.
- In large projects, Forkwing can [skip related tests](docs/how-it-works.md#which-tests-can-it-miss) even when the check passes.

## Install

Use [Node.js](https://nodejs.org/en/download) 20+ in your project.

| Agent | Command | Installed file |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest --agent pi` | `.agents/skills/forkwing/SKILL.md` |

Reopen the project. Start with `$forkwing` (Codex), `/forkwing` (Claude Code), `@forkwing` (OpenCode) or `/skill:forkwing` (Pi). Pi needs project trust and an extension to share tasks.

Use Python 3.9+ on macOS or Linux, Git for comparisons and a Chrome-based browser for pages.

Codex `--hint` adds a line to `AGENTS.md`. Add `--remove` to uninstall. Edited files and logs stay.

[Install guide](docs/install.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [Agent instructions](skills/forkwing/SKILL.md) · [All results](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache License 2.0](LICENSE)

**Forkwing** is a skill that helps developers split a list of tickets among coding agents and test their changes together.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/hero.svg" width="560" alt="Scripted example. Six shop tasks fold into five paper birds. Two tasks share a file. One of nine tests fails because anyone can download orders. After the repair all nine pass."></p>

**Install for Codex** `npx forkwing@latest`<br>
**Remove** `npx forkwing --remove`<br>
[Claude Code, OpenCode and Pi](#install)

## What you get

### Half the price on 20 known tickets

We asked Forkwing to keep costs low on [20 public Ansible tickets](docs/tests/public-check.md). It solved **19 for $2.72** and broke no other tests. Claude Code alone solved 19 for $5.52. We ran each list of ten once. We’re preparing a test on fresh tickets.

<p align="center"><a href="docs/assets/public.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/public.svg" width="640" alt="The ribbons show the cost of 20 known tickets. Forkwing asked for low cost $2.72 with 19 of 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing without that wish $6.04 with 19. mattpocock/skills $9.08 with 20."></a></p>

Add this line to your list of tickets.

> Keep the cost of this work as low as you can, but the results must not get worse.

A small model starts each task. Your main agent tests the changes together and fixes new failures. Without that line, workers use your current model.

### The price looks right. The cart breaks.

Change `4.5` to `4.50 EUR`. The price test passes, but the cart can’t add text. Forkwing finds callers of `price()` and reports a new failure in `test_cart.py`.

<p align="center"><a href="docs/assets/cart.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/f6d97b27ab48072c2e7a62291e764edc73f7313ae0cd0fa5b960f002844b0ba3/docs/assets/cart.svg" width="640" alt="Scripted replay. The price test passes. A paper bird follows the call to cart.py. Forkwing reports NEW FAIL in test_cart.py with a TypeError. After a fix the runner says OK but ran zero tests. Forkwing cannot tell whether the fix worked. It reports INCOMPLETE and NOT RUN."></a></p>

After the fix, a typo selects zero tests. Python reports `Ran 0 tests` and `OK`. Forkwing says `NOT RUN`. If a related test file didn’t run, the check is `INCOMPLETE`. Hidden output can give you `OK` with `test count unknown`. [Replay the example](docs/assets/replay.md#the-old-test-and-the-empty-run)

In [small Python, JavaScript and Go examples we wrote](docs/tests/check-patches.md), Forkwing caught **27 of 30 broken changes** and passed all 30 good ones. The increase from 20 to 27 came entirely from Go.

### A whole program from a request

Tell your agent who needs the program and why. Forkwing asks it to try the program as that person would. Does “no onion” reach the café kitchen?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

Two AI testers judged programs for [12 requests](docs/tests/new-programs.md#third-try-passed) without knowing who made them. They preferred programs built with Forkwing’s December 28 guide to those from Claude Code alone **17 times out of 24**. We tested the [current guide](docs/tests/whole-wish.md) only against that guide. We haven’t compared it with Claude Code alone.

## See the page at phone size

Forkwing checks your page at desktop and phone sizes. The family tree form showed `[object HTMLLabelElement]` where a question belonged.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A bird adds a child and tries an impossible date. A pencil circles object HTMLLabelElement. After the repair the question is back."></picture></p>

[Watch the repair](docs/assets/replay.md#the-films). If the browser can’t start with its sandbox on, Forkwing stops the page check.

## One reminder before “Done”

Did anyone test the changes together? If that check is missing, failed or out of date, Forkwing asks your agent once to finish it.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="640" alt="Animation. A lime bird wants to leave with a note that says Done. A red and white barrier comes down, because each task was tested alone but nobody tested all changes together. The bird turns back and all tests run on the finished work. Nothing new fails, the barrier opens and the bird flies out."></p>

Claude Code includes the [reminder](docs/install.md#ask-once-for-the-last-check). Install with `--no-gate` to skip it. In Codex, OpenCode and Pi, add `--gate` to turn it on.

## Run Qwen or another local model

Start a model that can use tools. Open Pi with `npx forkwing --local pi`. For [other agents](docs/install.md#run-with-a-local-model), replace `pi` with `opencode` (OpenCode 1 or 2), `claude` or `codex`.

Forkwing connects your agent to the model through a relay. It shares file names and any test command it finds. It asks the server to limit thinking and retries a looping reply once. It can remind the agent once about a missing edit or test.

<p align="center"><a href="docs/assets/local.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0000000000000000000000000000000000000000000000000000000000000000/docs/assets/local.svg" width="640" alt="Illustration. The same agent and local model try to fix a cart total. Alone, the model thinks and stops without a change. With the relay, the agent edits cart.py and runs the test."></a></p>

The relay uses only local connections and leaves your settings unchanged. Servers, plugins and commands can still go online.

<!-- LOCAL -->
We are measuring how much it helps.
<!-- /LOCAL -->

## When you will not notice a difference

- **One small change with a strong model?** Just ask your agent.
- With different task assignments on the same tickets, two low-cost runs solved 20 for $5.68 and 19 for $1.77.
- Without the low-cost request, Forkwing [cost 9% more](docs/tests/public-check.md) than Claude Code alone. Both solved 19 of 20 tickets.
- On [the first five programs](docs/tests/showcase.md) and [the repeat](docs/tests/five-again.md), testers preferred Claude Code alone more often.
- Our [small local model test](docs/tests/local-hardware.md) found no gain. It didn’t test this relay.
- <!-- REPLAY --> On [real Ansible patches](docs/tests/check-patches.md#replay-of-saved-work), the second replay failed our rule. Forkwing caught six of seven broken changes but left all seven good changes in doubt. Each counted as a false alarm.

## Install

Run one command in your project with [Node.js](https://nodejs.org/en/download) 20 or newer.

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest --agent pi` | `.agents/skills/forkwing/SKILL.md` |

Reopen your project. Start your request with `$forkwing` in Codex, `/forkwing` in Claude Code, `@forkwing` in OpenCode or `/skill:forkwing` in Pi. Pi needs project trust and an extension to share tasks.

Use Python 3.9+ on macOS or Linux, Git for comparisons and a Chrome-based browser for pages.

For Go, use `go test -json` so Forkwing can see which tests ran. If the check hits a file or time limit, review the skipped files and copy [the command to finish](docs/how-it-works.md#when-a-check-is-incomplete).

In Codex, add `--hint` to put a line about Forkwing in `AGENTS.md`. To remove Forkwing, add `--remove` to your install command. Edited files and logs stay.

[Install guide](docs/install.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [Agent instructions](skills/forkwing/SKILL.md) · [All results](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache License 2.0](LICENSE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

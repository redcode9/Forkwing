**Forkwing** is a skill that helps developers split a list of tickets among coding agents and test their changes together.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/hero.svg" width="560" alt="Scripted example. Six shop tasks fold into five paper birds. Two tasks share a file. One of nine tests fails because anyone can download orders. After the repair all nine pass."></p>

**Install for Codex** `npx forkwing@latest`<br>
**Remove** `npx forkwing --remove`<br>
[Claude Code, OpenCode and Pi](#install)

## What you get

### A third of the price on a rerun

<!-- PRICE -->
On a low-cost rerun of [20 known public tickets](docs/tests/public-check.md), Forkwing solved **19 for $1.77**. Claude Code alone solved 19 for $5.52. The first low-cost run solved all 20 for $5.68. We’ve since replaced the rule for choosing a model with a simpler one. We’re preparing a test on fresh tickets.
<!-- /PRICE -->

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/c6ecf7483e55d81747c8cae5ea2b8a85ef24269fb80cf6e4cf636d87d6a8bd6c/docs/assets/public.svg" width="640" alt="Animated chart. Five paper birds pull ribbons as long as the price of twenty public tickets. Forkwing asked for low cost $1.77 with 19 of 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing without that wish $6.04 with 19. mattpocock/skills $9.08 with 20."></p>

Paste your tickets into one message. Add this line.

> Keep the cost of this work as low as you can, but the results must not get worse.

That tells your agent to start each task with a small model. Your main agent tests all the changes together and fixes new failures. By default, workers use your current model.

### The price looks right. The cart breaks.

You change a price from the number `4.5` to the text `4.50 EUR`. The price test passes. But the cart can’t add text. Forkwing finds the code that calls `price()` and reports a new failure in `test_cart.py`.

<p align="center"><a href="docs/assets/cart.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/f6d97b27ab48072c2e7a62291e764edc73f7313ae0cd0fa5b960f002844b0ba3/docs/assets/cart.svg" width="640" alt="Scripted replay. The price test passes. A paper bird follows the call to cart.py. Forkwing reports NEW FAIL in test_cart.py with a TypeError. After a fix the runner says OK but ran zero tests. Forkwing cannot tell whether the fix worked. It reports INCOMPLETE and NOT RUN."></a></p>

After the fix, a typo selects zero tests. Python reports `Ran 0 tests` and `OK`. Forkwing says `NOT RUN`. If a related test file didn’t run, the check is `INCOMPLETE`. If the command hides its output, you may see `OK` with `test count unknown`. [Replay the example](docs/assets/replay.md#the-old-test-and-the-empty-run)

Forkwing looks for tests that use the code you changed. We wrote [small examples in Python, JavaScript and Go](docs/tests/check-patches.md). Forkwing caught **27 of 30 broken changes** and passed all 30 good ones.

### A whole program from a request

Tell your agent who will use the program and what they need. Forkwing asks your agent to try it as that person would. Watch the café order go from the table to the kitchen. Does “no onion” make it through?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

In [late December tests](docs/tests/new-programs.md#third-try-passed), two AI testers compared programs for 12 requests without knowing who made them. They preferred the programs built with Forkwing’s guide to those from Claude Code alone **17 times out of 24**. We [tested the current guide](docs/tests/whole-wish.md) only against that December guide.

## See the page at phone size

Forkwing opens your page at desktop and phone sizes. When the agent added a child to this family tree, the form showed `[object HTMLLabelElement]` where a question belonged.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A bird adds a child and tries an impossible date. A pencil circles object HTMLLabelElement. After the repair the question is back."></picture></p>

We [replayed the same steps before and after the fix](docs/assets/replay.md#the-films). If the browser can’t start with its sandbox on, Forkwing stops the page check.

## One reminder before “Done”

Each agent tested its own change. Did anyone test them together? If that check is missing, failed or out of date, Forkwing asks your agent once to finish it.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="640" alt="Animation. A lime bird wants to leave with a note that says Done. A red and white barrier comes down, because each task was tested alone but nobody tested all changes together. The bird turns back and all tests run on the finished work. Nothing new fails, the barrier opens and the bird flies out."></p>

Claude Code includes the [reminder](docs/install.md#ask-once-for-the-last-check). Install with `--no-gate` to skip it. In Codex, OpenCode and Pi, add `--gate` to turn it on.

## When you will not notice a difference

- **One small change with a strong model?** Just ask your agent.
- Without the low-cost request, Forkwing [cost 9% more](docs/tests/public-check.md) than Claude Code alone. Both solved 19 of 20 tickets.
- On [the first five programs](docs/tests/showcase.md) and [the repeat](docs/tests/five-again.md), testers preferred Claude Code alone more often.
- Our tests haven’t shown a gain with [small local models](docs/tests/local-hardware.md).
- <!-- REPLAY --> On [real Ansible patches](docs/tests/check-patches.md#replay-of-saved-work), the second replay failed our rule. Forkwing caught six of seven broken changes but left all seven good changes in doubt. Each counted as a false alarm.

## Install

Run one command in your project with [Node.js](https://nodejs.org/en/download) 20 or newer. The installer tells you how to start.

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest --agent pi` | `.agents/skills/forkwing/SKILL.md` |

Reopen your project. Start your request with `$forkwing` in Codex, `/forkwing` in Claude Code, `@forkwing` in OpenCode or `/skill:forkwing` in Pi. Pi needs project trust and an extension to share tasks.

The scripts need Python 3.9+ on macOS or Linux. Use Git to compare changes and a Chrome-based browser to check pages.

For Go, use `go test -json` so Forkwing can see which tests ran. If the check hits a file or time limit, review the skipped files and copy [the command to finish](docs/how-it-works.md#when-a-check-is-incomplete).

In Codex, add `--hint` to put a line about Forkwing in `AGENTS.md`. To remove Forkwing, add `--remove` to your install command. Edited files and logs stay.

[Install guide](docs/install.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [Agent instructions](skills/forkwing/SKILL.md) · [All results](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache License 2.0](LICENSE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

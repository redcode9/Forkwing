**Forkwing is a skill for developers with a list of tickets.** Your coding agent shares the list with other agents. Then it tests their changes together and runs old tests that use the changed code.

Use [Node.js](https://nodejs.org/en/download) 20 or newer in your project.

- Install for Codex with `npx forkwing@latest`. [Claude Code, OpenCode and Pi](#install)
- Remove it with `npx forkwing --remove`.

In [small examples we wrote](docs/tests/check-patches.md), Forkwing caught **27 of 30 broken changes**. The old check caught 20. All seven extra catches were in Go. Both checks passed all 30 clean changes.

## Give your agent a list

```text
$forkwing Fix these in my shop
- Ignore capitals in search
- Fix the typo in the title
- Let only admins download orders
- Round tax to the cent
- Show the total with tax
- Reject a blank email
```

Six tasks, five agents. Two changes to the same file go to one agent.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/hero.svg" width="830" alt="Scripted example. Six shop tasks fold into five paper birds. Two tasks share a file. One of nine tests fails because anyone can download orders. After the repair all nine pass."></p>

## The price looks right. The cart breaks.

A price changes from the number `4.5` to the text `4.50 EUR`. The price test passes, but the cart can't add text. Forkwing reports a new failure in `test_cart.py`.

<p align="center"><a href="docs/assets/cart.svg"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/cart.svg" width="830" alt="Scripted replay. The price test passes. A paper bird follows the call to cart.py. Forkwing reports NEW FAIL in test_cart.py with a TypeError. After a fix the runner says OK but ran zero tests. Forkwing cannot tell whether the fix worked. It reports INCOMPLETE and NOT RUN."></a></p>

After a repair, a typo in the filter selects zero tests. Python says `OK`. Forkwing cannot tell whether the repair worked. It reports `INCOMPLETE` and `NOT RUN`. [Replay it](docs/assets/replay.md#the-old-test-and-the-empty-run)

Forkwing looks for callers in Python, JavaScript and Go. Use `go test -json`. A package summary alone cannot show which tests ran. If it cannot tell whether a failure is new, it reports `UNKNOWN` and exits with an error. If a large check hits the file or time limit, review the skipped files and copy [the printed `--full-related` command](docs/how-it-works.md#when-a-check-is-incomplete).

<!-- REPLAY -->
On [real Ansible patches](docs/tests/check-patches.md#replay-of-saved-work), the second replay failed our rule. It caught six of seven broken changes but left all seven clean checks open. Each counted as a false alarm.

## One reminder before the agent stops

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="830" alt="Animation. A lime bird wants to leave with a note that says Done. A red and white barrier comes down, because each task was tested alone but nobody tested all changes together. The bird turns back and all tests run on the finished work. Nothing new fails, the barrier opens and the bird flies out."></p>

In Claude Code the gate asks your agent once to finish a missing, failed or out-of-date check. Install with `--no-gate` to skip it. The other hosts need `--gate` to turn it on. [How the reminder works](docs/how-it-works.md)

## Ask for a whole program

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

Each request had five to eight more points. We filmed the programs afterwards.

In [an earlier comparison](docs/tests/new-programs.md) two AI testers tried twelve pairs without knowing who built each program. They chose Forkwing 17 times out of 24.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/twelve.svg" width="830" alt="Animated chart. Two paper birds pull ribbons as long as the work took. Forkwing needed 59 minutes and $9.86 for twelve programs, Claude Code alone 75 minutes and $11.53. A heart stands for each time a tester liked a program best: 17 of 24 for Forkwing, 7 for Claude Code alone."></p>

## One request, four ways

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race.webp" width="830" alt="Film. The same request for a small browser game goes to four agents. Four clocks run until the first pictures of the games appear, then the same keys play all four games. Forkwing took 6:33 and $0.94, Claude Code alone 8:07 and $1.29, Superpowers 11:21 and $1.18, mattpocock/skills 9:39 and $1.40. The tester liked the game by Claude Code alone best."></picture></p>

In [the first five programs](docs/tests/showcase.md) and [the repeat](docs/tests/five-again.md), testers liked the programs of Claude Code alone more often. On the repeat they chose Claude Code alone six times out of ten and Forkwing twice.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/five.svg" width="830" alt="Animated chart. Four paper birds pull ribbons as long as five programs took. Forkwing 23 minutes, $3.73 and 2 of 10 hearts. mattpocock/skills 42 minutes, $8.03 and 1 heart. Superpowers 44 minutes, $5.23 and 1 heart. Claude Code alone 52 minutes, $5.88 and 6 hearts."></p>

We ran both comparisons, one try per request each time.

## Check the page at phone size

Forkwing opens the page at desktop and phone sizes. It spotted `[object HTMLLabelElement]` where a form should ask a question.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A bird adds a child and tries an impossible date. A pencil circles object HTMLLabelElement. After the repair the question is back."></picture></p>

It also found a freezer list that silently lost edits.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy.webp" width="830" alt="Film. The clumsy user changes a number in the freezer list from 3 to 6, forgets to save, goes elsewhere and comes back. In the program as first built the number is 3 again, without a word. After the repair the 6 is still there."></picture></p>

We [replayed both faults](docs/tests/look.md) before and after the fixes. If the browser fails to start, Forkwing does not retry without its sandbox.

## What did the tickets cost?

By default workers use your session's model. Ask to keep costs low and the host's small model starts each task. Your agent checks all changes together and fixes new failures. It takes over a task after two failed repairs in a row.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/c6ecf7483e55d81747c8cae5ea2b8a85ef24269fb80cf6e4cf636d87d6a8bd6c/docs/assets/public.svg" width="830" alt="Animated chart. Five paper birds pull ribbons as long as the price of twenty public tickets. Forkwing asked for low cost $1.77 with 19 of 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing without that wish $6.04 with 19. mattpocock/skills $9.08 with 20."></p>

With default settings, Forkwing and Claude Code alone each solved [19 of 20 public tickets](docs/tests/public-check.md). Forkwing cost 9% more. We found no clear advantage.

Our first low-cost attempt cost $5.68 and missed its target. A formula chose Sonnet for every ticket. After a fix, Haiku and Sonnet solved 19 for $1.77 on the same tickets. We removed the formula. The result still needs a test on fresh tickets.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/receipts.svg" width="830" alt="Five till receipts, each exactly as long as its price, for ten tickets done twice. Opus alone $14.77 with 19 of 20 solved. Opus, asked for low cost, $11.49 with 19. Forkwing, asked for low cost, $4.88 with 20. Forkwing with only Haiku $0.87 with 18. Haiku alone $0.88 with 17."></p>

On [ten known tickets, twice](docs/tests/small-first.md), we asked “Keep the cost of this work as low as you can, but the results must not get worse.” Opus with the same sentence was faster, 40 minutes against 48.

## Longer lists

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/tape.svg" width="830" alt="Three folded paper tapes with the minutes for 65 real tickets. Forkwing 36, 35 and 9. Claude Code alone 38, 41 and 21. Superpowers 70, 46 and 26. The parts are 40 new tickets, 12 new ones done twice and 13 that were mostly known."></p>

Each workflow missed one of 65 tickets. On the [40 new tickets](docs/tests/backlog-check.md), Forkwing's time lead over Claude Code alone was too small to count and it cost more, $11.74 against $8.70.

We left out a [second reader](docs/tests/second-reader.md#can-the-reader-show-a-failure). It flagged 26 of 94 good results and found at most one of nine faults.

## Install

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest --agent pi` | `.agents/skills/forkwing/SKILL.md` |

The installer prints how to start. Pi needs project trust and an extension to share tasks. For one small change, just ask your agent.

The scripts need Python 3.9+ on macOS or Linux. Use Git for comparisons and a Chrome-based browser for pages. Only `--hint` adds a line about Forkwing to Codex's `AGENTS.md`.

Add `--remove` to your install command. Edited files and logs stay.

[Install guide](docs/install.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [Agent instructions](skills/forkwing/SKILL.md) · [All results](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache License 2.0](LICENSE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/hero.svg" width="830" alt="Animation in folded paper. A lime bird pulls a ribbon with the name Forkwing. Below hangs a list of six wishes for a shop. The wishes fold into five birds, the two wishes for the same file share one, and all fly at the same time. They unfold into one finished page. Nine tests run and one fails, because anyone can download the orders. That piece folds up again, flies a loop and comes back repaired. Then 9 of 9 tests pass."></p>

**You write the list. Forkwing splits it among coding agents, tests the result as a whole and sends back what fails.**

Works in Claude Code, Codex, OpenCode and Pi. With [Node.js](https://nodejs.org/en/download) 20 or newer, run this in your project:

```sh
npx forkwing@latest --agent claude-code
```

Then tell your agent:

```text
/forkwing My shop needs this:
- the search ignores capitals
- only admins download the orders
- show the total with tax
- refuse an empty email
```

## Or ask for a whole program

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Film. The first words of three requests on paper, and the real programs that came out. A family tree answers who Sara is: your first cousin. Built in 7:17 for $1.28. A shift planner for a bakery fills the week after two clicks and says that 5 places stay empty, because nobody fits without breaking a rule. Built in 4:44 for $0.84. In a café the waiter sends a toast without onion from the phone, and it appears in the kitchen. Built in 5:41 for $0.97."></picture></p>

These are only the first words, five to eight points followed. We filmed the finished programs later.

Twelve such requests went to Forkwing and to Claude Code alone. Two AI testers tried every program without knowing its maker.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/twelve.svg" width="830" alt="Animated chart. Two paper birds pull ribbons as long as the work took. Forkwing needed 59 minutes and $9.86 for twelve programs, Claude Code alone 75 minutes and $11.53. A heart stands for each time a tester liked a program best: 17 of 24 for Forkwing, 7 for Claude Code alone."></p>

[All twelve, with every fault we found](docs/tests/new-programs.md)

## One request, four ways

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race.webp" width="830" alt="Film. The same request for a small browser game goes to four agents. Four clocks run until the first pictures of the games appear, then the same keys play all four games. Forkwing took 6:33 and $0.94, Claude Code alone 8:07 and $1.29, Superpowers 11:21 and $1.18, mattpocock/skills 9:39 and $1.40. The tester liked the game by Claude Code alone best."></picture></p>

Later we repeated this with five requests. Forkwing was the fastest and cheapest, but testers liked the programs of Claude Code alone more often.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/five.svg" width="830" alt="Animated chart. Four paper birds pull ribbons as long as five programs took. Forkwing 23 minutes, $3.73 and 2 of 10 hearts. mattpocock/skills 42 minutes, $8.03 and 1 heart. Superpowers 44 minutes, $5.23 and 1 heart. Claude Code alone 52 minutes, $5.88 and 6 hearts."></p>

One try each is an example, not a proof. [All checks and faults](docs/tests/five-again.md)

## It tries what it built

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="Film. The new family tree on a computer and a phone. A bird looks for Sara, adds a child and types a date that does not exist. Then a red pencil circles a line that says object HTMLLabelElement, where a question should be. After the repair the question is back: Kind, by birth."></picture></p>

Forkwing saw `[object HTMLLabelElement]` in its own form, where a question should be, and repaired it. In a freezer list it noticed that a change is lost if you forget to save. If you print something, it looks at the paper too.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy.webp" width="830" alt="Film. The clumsy user changes a number in the freezer list from 3 to 6, forgets to save, goes elsewhere and comes back. In the program as first built the number is 3 again, without a word. After the repair the 6 is still there."></picture></p>

We replayed both faults with the first saved version and the finished program. [What Forkwing still misses](docs/tests/look.md)

## It finds what a change broke elsewhere

Here an agent changes how prices look, and its own test passes. But the cart uses the same file and breaks. Forkwing also runs the cart's old test, so the cart gets repaired.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/cart.svg" width="830" alt="Animation. An agent changes how prices look, from 4.5 to 4.50 EUR, and its own test passes. A red thread leads from prices.py to cart.py. The lime bird follows it and runs the old test of the cart, which fails with a TypeError. The cart is repaired and shows 6.49 EUR again. Nothing new fails."></p>

## It stops at an unfinished list

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="830" alt="Animation. A lime bird wants to leave with a note that says Done. A red and white barrier comes down, because each task was tested alone but nobody tested all changes together. The bird turns back and all tests run on the finished work. Nothing new fails, the barrier opens and the bird flies out."></p>

When several agents shared your list, a small script in Claude Code stops the lead that wants to finish without the last test. It does so once, so nobody gets stuck. If you never shared a list, it does not stop you. [How it works](docs/how-it-works.md)

## It can work for less

Add `Keep the cost low, but the results must not get worse.` A small model then does the work, and your strong one checks and repairs it.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/c6ecf7483e55d81747c8cae5ea2b8a85ef24269fb80cf6e4cf636d87d6a8bd6c/docs/assets/public.svg" width="830" alt="Animated chart. Five paper birds pull ribbons as long as the price of twenty public tickets. Forkwing asked for low cost $1.77 with 19 of 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing without that wish $6.04 with 19. mattpocock/skills $9.08 with 20."></p>

These are real tickets with hidden tests that others wrote. Sonnet was the strong model and Haiku the small one. This was our second try with these tickets: in the first, a mistake of ours kept Haiku from working, and low cost missed its goal of half the price. New tickets still have to confirm the $1.77. Without that wish Forkwing cost 9% more than Claude Code alone and had no advantage that counts. [All sessions, rules and doubts](docs/tests/public-check.md)

With Opus as the strong model it was a third of the price too:

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/receipts.svg" width="830" alt="Five till receipts, each exactly as long as its price, for ten tickets done twice. Opus alone $14.77 with 19 of 20 solved. Opus, asked for low cost, $11.49 with 19. Forkwing, asked for low cost, $4.88 with 20. Forkwing with only Haiku $0.87 with 18. Haiku alone $0.88 with 17."></p>

Each paper is as long as its price, for ten tickets done twice. Below it: how many were solved. Opus with the same sentence was faster, 40 minutes against 48. [How we tested](docs/tests/small-first.md)

## Long lists of real tickets

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/tape.svg" width="830" alt="Three folded paper tapes with the minutes for 65 real tickets. Forkwing 36, 35 and 9. Claude Code alone 38, 41 and 21. Superpowers 70, 46 and 26. The parts are 40 new tickets, 12 new ones done twice and 13 that were mostly known."></p>

Each of the three missed one ticket of 65. On the 40 new ones Forkwing's lead over Claude Code alone is too small to count, and it cost more, $11.74 against $8.70. [All sessions](docs/tests/backlog-check.md)

## More things to say

```text
/forkwing Yesterday's session stopped halfway. Finish it.
/forkwing Move our customers to the new database.
/forkwing Find three bugs in this project and fix them.
```

In Codex write `$forkwing`. For one small change just ask your agent. Forkwing can't make a very small model good at coding. We built a plugin for that, and [it did not help](docs/tests/local-hardware.md).

## Install

It adds one folder to your project and changes nothing else. It is free under the [Apache License 2.0](LICENSE). The two test scripts need Python 3.9 or newer on macOS or Linux, and Chrome or a similar browser to look at pages.

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest`, then trust the project | `.agents/skills/forkwing/SKILL.md` |

[Help, update or remove](docs/install.md) · [Come from Superpowers](skills/forkwing/references/migration.md) · [The instructions your agent reads](skills/forkwing/SKILL.md) · [All tests, also the ones we lost](docs/README.md) · [Replay the pictures](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

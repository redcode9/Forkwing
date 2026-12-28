<p align="center"><a href="https://github.com/redcode9/Forkwing"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/3ea24c3794c5f44ae20c384c6a6711cb68efe796fe9f253f9d597d2a1efb3e2a/docs/assets/banner.svg" width="900" alt="Forkwing. Six paper birds fly behind a lime lead bird."></a></p>

<h3 align="center">Hand your coding agent the whole list. Get it back finished and tested.</h3>

<p align="center">Works in Claude Code, Codex, OpenCode and Pi.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/forkwing"><img src="https://img.shields.io/npm/v/forkwing?logo=npm&amp;label=npm&amp;color=cb3837" alt="npm version"></a>
  <a href="https://github.com/redcode9/Forkwing/releases/latest"><img src="https://img.shields.io/github/v/release/redcode9/Forkwing?logo=github&amp;label=release&amp;color=7164da" alt="GitHub release"></a>
  <a href="https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain"><img src="https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&amp;label=tests&amp;logo=githubactions&amp;logoColor=white" alt="Tests on main"></a>
</p>

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/tickets.svg" width="760" alt="Animation of six tickets in one repository. Five agents take them, and the two tickets that change orders.py go to the same agent. One command then repeats nine tests. One fails, because a regular user can download the export. The ticket goes back to its agent, all nine tests pass and one diff in five files remains."></p>

You write down what you want. Forkwing gives each job to its own agent, lets them work at the same time and tests everything together. What broke goes back to the agent that broke it.

## One wish, four ways

Someone who can't read code asked for a browser game. We gave the same words to four agents and filmed them.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/748541e931ff7bf30f06fb8ac9a867820899f9b0ad8cf319224d46b31f0eb9cc/docs/assets/game.webp" width="800" alt="Film. Someone types a wish for a game about a fox in a dark forest. Four agents build it side by side. Then the same keys play all four games. Forkwing took 6:33 and $0.94, Claude Code alone 8:07 and $1.29, Superpowers 11:21 and $1.18, mattpocock/skills 9:39 and $1.40. All four met 16 of 16 checks."></p>

We also built twelve other wishes, from a gradebook to a music player. For each, two AI testers used the results without knowing who built what.

| Twelve programs together | Checks met | Time | Cost | Testers' favourite |
|---|---:|---:|---:|---:|
| **Forkwing** | **328 of 336** | **59 min** | **$9.86** | **17 of 24** |
| Claude Code alone | 326 of 336 | 75 min | $11.53 | 7 of 24 |

Before it writes code, your agent thinks about what the person who uses the program would miss after a week. One try each is an example, not a proof. [How we tested](docs/new-programs.md)

Earlier we built five programs, with other popular skills too:

| Five programs together | Checks met | Time | Cost | Testers' favourite |
|---|---:|---:|---:|---:|
| **Forkwing** | 159 of 160 | **23 min** | **$3.73** | 2 of 10 |
| Claude Code alone | **160 of 160** | 52 min | $5.88 | **6 of 10** |
| Superpowers | 157 of 160 | 44 min | $5.24 | 1 of 10 |
| mattpocock/skills | 156 of 160 | 42 min | $8.03 | 1 of 10 |

The films show the first round of these five wishes:

<details>
<summary>A program for a bicycle shop</summary>
<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/ce597900ba3dd82b013f166eed744242257cef84eda0b1fd33bbb3bb69b84f23/docs/assets/shop.webp" width="800" alt="Film. Four agents build a program with products, customers and invoices. Then the same invoice is made in all four. Forkwing took 9:08 and $0.91. The tester liked its program best."></p>
</details>
<details>
<summary>A website for a restaurant (the booking fails in Superpowers' site)</summary>
<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/ce597900ba3dd82b013f166eed744242257cef84eda0b1fd33bbb3bb69b84f23/docs/assets/restaurant.webp" width="800" alt="Film. Four agents build a website with a menu and bookings. Then the same table is booked in all four, and the booking fails in the site by Superpowers. Forkwing took 6:09 and $0.98. The tester liked the site by Claude Code alone best."></p>
</details>
<details>
<summary>An app for your money</summary>
<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/ce597900ba3dd82b013f166eed744242257cef84eda0b1fd33bbb3bb69b84f23/docs/assets/money.webp" width="800" alt="Film. Four agents build an app for income, spending and budgets. Then the same entries are made in all four. Forkwing took 7:11 and $1.12. The tester liked the app by Claude Code alone best."></p>
</details>
<details>
<summary>A tool that cleans a Mac (not shown: emptying the Trash fails in Forkwing's tool)</summary>
<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/ce597900ba3dd82b013f166eed744242257cef84eda0b1fd33bbb3bb69b84f23/docs/assets/cleaner.webp" width="800" alt="Film. Four agents build a tool that moves caches to the Trash. Then the same files are cleaned in all four. Forkwing took 8:05 and $1.08. The tester liked the tool by mattpocock/skills best."></p>
</details>

There Forkwing was fastest and cheapest, but Claude Code alone made the favourite more often. [All checks and faults](docs/five-again.md)

Forkwing opens what it built, at the size of a computer and a phone, clicks through it and repairs what looks wrong. [How we tested](docs/look.md)

## Start

Open a terminal in your project and run this. You need [Node.js](https://nodejs.org/en/download) 20 or newer.

```sh
npx forkwing@latest --agent claude-code
```

Then start your agent and tell it what you want.

```text
/forkwing I need these things in my shop:
- the search should ignore capital letters
- only admins may download the orders
- show the total with tax
- an empty email must not be accepted
```

Forkwing adds one folder with instructions to your project and changes nothing else.

## What you can ask for

| You want to | Say |
|---|---|
| Work through a list | `/forkwing Do these six tickets.` and paste them |
| Spend less | Add `Keep the cost low, but the results must not get worse.` |
| Continue after a break | `/forkwing Yesterday's session stopped halfway. Finish it.` |
| Change something risky | `/forkwing Move our customers to the new database.` |
| Find out what is wrong | `/forkwing Find three bugs in this project and fix them.` |

In Codex write `$forkwing` instead of `/forkwing`.

## What it catches

**A change that breaks something else.** An agent changes how prices look and its own test passes, but the cart needed the old prices. Forkwing also runs the tests of everything that uses the changed file.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/3ea24c3794c5f44ae20c384c6a6711cb68efe796fe9f253f9d597d2a1efb3e2a/docs/assets/old-test.svg" width="640" alt="Animation of a file map. An agent changes prices.py and test_prices.py passes. The cart uses prices.py too. The check command runs test_cart.py, which the agent did not run, and reports NEW FAIL with a TypeError. After cart.py is repaired nothing new fails."></p>

**A door that was left open.** The download button is hidden from normal users, but the address still works. For access, money or stored data, Forkwing has the agent test what must be refused.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/refused.svg" width="640" alt="Animation with two browser windows. The admin sees a Download button and gets two orders. The regular user sees no button, opens /orders.csv directly and gets 200 OK with the same two orders. After the fix, the same request returns 403 Forbidden."></p>

**Two agents in one file.** The second would overwrite the first. Forkwing sees that before they start and gives both jobs to one agent.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/same-file.svg" width="640" alt="Animation of the same page in two browser windows. On the left, two agents save their own copy of orders.py. The total 792 appears, but the heading is Ordres again and its test fails. On the right, one agent makes both edits. The heading is Orders, the total is there and all nine tests pass."></p>

## What it costs

If you ask for low cost, a small model does the work and your strong model checks and repairs it. We gave the same ten tickets to Claude Code in five ways, each two times.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/6ff61db2b21e6ab3ea722a496f64a2fdf7f8be222860784f11069ed194b2ff82/docs/assets/prices.svg" width="640" alt="Bar chart of the price of ten tickets, done twice. Opus alone cost $14.77 and solved 19 of 20. Opus alone, asked for low cost, cost $11.49 and solved 19. Forkwing, where Haiku works and Opus checks, cost $4.88 and solved 20. Forkwing with Haiku only cost $0.87 and solved 18. Haiku alone cost $0.88 and solved 17."></p>

This is one project, not a promise. Without that request a list of tickets usually costs more, because several agents read your project. [How we tested](docs/small-first.md)

## Is it faster?

On 65 real tickets from three open-source projects, Forkwing took less time than Claude Code alone and Superpowers. All three solved 64.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/bab7117d0e844dc1806d2da16642fdcbd6bfd622ceb113e51b690758bcd70988/docs/assets/minutes.svg" width="640" alt="Bar chart of the time in three checks. For 40 new tickets, ten at a time, Forkwing took 36 minutes, the agent alone 38 and Superpowers 7.1.0 70. For 12 new tickets, each done twice, 35, 41 and 46. For 13 tickets from Ansible, most of them known to us, 9, 21 and 26. In each check all three solved the same number of tickets."></p>

On new tickets the lead over Claude Code alone was too small to call it a win. [All sessions and limits](docs/backlog-check.md)

## Install for another agent

| Agent | Command | Where you find it |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |
| Pi | `npx forkwing@latest`, then trust the project | `.agents/skills/forkwing/SKILL.md` |

[Help with the installation](docs/install.md) · [Update or remove](docs/install.md#upgrade-or-remove) · [Come from Superpowers](skills/forkwing/references/migration.md)

## When you don't need it

For one small change, just ask your agent. Forkwing helps with whole programs, long lists, interrupted work and risky changes. It can't make a very small model good at coding.

## More

[How it works](docs/how-it-works.md) · [The instructions your agent reads](skills/forkwing/SKILL.md) · [All tests, also the ones we lost](docs/README.md) · [Replay the animations](docs/assets/replay.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Credits](NOTICE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

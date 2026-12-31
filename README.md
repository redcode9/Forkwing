<h1 align="center">Forkwing</h1>
<h3 align="center">Give your AI coding agent the whole to-do list,<br>not one task at a time.</h3>

<div align="center">

[![npm version](https://img.shields.io/npm/v/forkwing?label=npm&color=93c122)](https://www.npmjs.com/package/forkwing) [![Tests](https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&label=tests)](https://github.com/redcode9/Forkwing/actions) [![Node.js 20 or newer](https://img.shields.io/badge/Node.js-20%2B-5fa04e?logo=nodedotjs&logoColor=white)](https://nodejs.org/en/download) [![Python 3.9 or newer](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/downloads/) [![Apache License 2.0](https://img.shields.io/badge/license-Apache%202.0-1b1830)](LICENSE) [![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

</div>

Forkwing is a free add-on for Claude Code, Codex, OpenCode and Pi. You write down everything you want changed in your project. Forkwing shares separate tasks among several agents that work at the same time. Then it has all their changes tested together.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/554796da807ee30d823c8f3fdf02e71bc1a6e2201bc0734f4747371bf71190ca/docs/assets/hero.svg" width="640" alt="Scripted replay. Six tickets go to five agents. Two tickets for one file share an agent. The combined test finds that anyone can download the orders. The same agent repairs it and all nine tests pass."></p>

## What you can do with it

### Get a whole list done

> /forkwing Search should ignore capitals. Round the tax to the cent. Only admins may download the orders. Refuse empty emails.

You don’t have to plan who does what. Tasks that change the same file go to the same agent, so there is less risk that one overwrites the other. If the final test finds a mistake, it goes back for repair.

### Find out what a change broke

A price now says `4.50 EUR` instead of `4.5`. It looks right, but the shopping cart can’t add it up anymore. Forkwing also runs older tests that depend on what changed, and finds the broken cart.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/554796da807ee30d823c8f3fdf02e71bc1a6e2201bc0734f4747371bf71190ca/docs/assets/cart.svg" width="640" alt="Scripted replay. A new price passes its own test. The cart uses the price too. Forkwing also tests the cart and finds that it cannot add up the prices."></p>

### Turn an idea into a program

> /forkwing I run a small café and our paper slips get lost between the tables and the kitchen.

Your agent builds the program. With Chrome or a similar browser, it then tries the program at computer and phone size and fixes the biggest problems it finds. These three came from requests like this one.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/wishes.webp" width="830" alt="Three requests and the programs they produced. A family tree identifies a cousin. Built in 7:17 for $1.28. A bakery planner leaves five shifts open when nobody fits. Built in 4:44 for $0.84. A café order arrives in the kitchen without onion. Built in 5:41 for $0.97."></picture></p>

## How it compares

### Half the price of Claude Code alone on 20 known tasks

We gave the same 20 real tasks from Ansible, a large open-source project, to each of these. Asked to save money, Forkwing solved [20 for $2.08](docs/results.md#known-tasks-from-a-public-list). Claude Code alone solved 19 for $5.52.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/2c060f8655e06a1046d824412a9261b43606b7455dd2f277b4b53c5cbd9e14ac/docs/assets/public.svg" width="640" alt="20 known Ansible tickets. Forkwing (low-cost request) $2.08 with 20 solved. Superpowers $4.94 with 20. Claude Code alone $5.52 with 19. Forkwing (default settings) $6.04 with 19. mattpocock/skills $9.08 with 20."></p>

You don’t have to ask for this anymore. Small tasks need no extra agents. If long tasks are shared out, a cheaper model starts them and your main model checks the result.

### Programs that testers preferred

Two AI testers compared programs for [12 requests](docs/results.md#new-programs) without knowing who had made them. They preferred the ones made with Forkwing **17 times out of 24** over those from Claude Code alone. We have improved the instructions since, but haven’t [repeated this comparison](docs/results.md#new-programs).

### Do I need it if I have Ultracode?

[Ultracode](https://code.claude.com/docs/en/workflows) shares work among many agents too. It is made for big jobs in Claude Code, and its guide says that it uses more tokens. Forkwing is made for a normal list and lets you ask for low cost. It also works in Codex, OpenCode and Pi, and its final test shows which failures are new. We haven’t compared the two yet.

## When you will not notice a difference

- For one small change, just ask your agent. You don’t need Forkwing.
- If you don’t ask to save money, Forkwing [cost 9% more](docs/results.md#known-tasks-from-a-public-list) than Claude Code alone, and both solved 19 of 20.
- Prices vary. [Other low-cost runs](docs/results.md#known-tasks-from-a-public-list) went from $1.77 with 19 solved to $5.68 with 20 solved. We ran each list once and knew these tasks from earlier tests.
- For [five other programs](docs/results.md#new-programs), and [when we repeated them](docs/results.md#new-programs), testers preferred Claude Code alone more often.
- It doesn’t find every mistake. In [our own examples](docs/results.md#finding-broken-changes) it caught 20 of 30 broken changes and raised no false alarm on 30 good ones. It missed eight of ten mistakes in Go.

## Install

You need [Node.js](https://nodejs.org/en/download) 20+ and Python 3.9+ on macOS or Linux. Open a terminal in your project and run the line for your agent.

| Agent | Run this once | Then start with |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | `/forkwing` |
| Codex | `npx forkwing@latest` | `$forkwing` |
| OpenCode | `npx forkwing@latest --agent opencode` | `@forkwing` |
| Pi | `npx forkwing@latest --agent pi` | `/skill:forkwing` |

Restart your agent, type the start word and paste your list. Pi needs an extension to share tasks among agents. To remove Forkwing, run the same line with `--remove`. Your own changes stay.

**Do you run an AI model on your own computer?** You can [try it with Forkwing](docs/install.md#run-with-a-local-model). This is experimental and we have not shown that it helps. In [our tests](docs/results.md#models-on-your-own-computer) one model solved 19 of 40 runs with Forkwing and 17 without. It broke working code in four runs with Forkwing and in none without. Another model did equally well both ways.

## Learn more

[Install guide](docs/install.md) · [How it works](docs/how-it-works.md) · [Test results](docs/results.md) · [Move from Superpowers](skills/forkwing/references/migration.md) · [What your agent reads](skills/forkwing/SKILL.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)

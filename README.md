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

### Less than half the price on 20 known tasks

We gave the same 20 real tasks from Ansible, a large open-source project, to each of these and asked Forkwing and Ultracode to save money.

| | Solved of 20 | Price |
|---|---:|---:|
| **Forkwing** | 19.0 | **$2.35** |
| Claude Code alone | 19.7 | $5.29 |
| Ultracode | 19 | $7.16 |

Forkwing and Claude Code alone ran three times, and this is the average. Ultracode ran once. We have not tested yet how cheap Claude Code alone gets when you ask it to save money. [All runs](docs/results.md#known-tasks-from-a-public-list)

These prices come from earlier versions that had to be asked. Now you don’t have to ask anymore. Small tasks need no extra agents. If long tasks are shared out, a cheaper model starts them and your main model checks the result.

### A small model on your own computer (experimental)

Small models lose the thread in a long list. Forkwing gives them one task at a time, tests each and takes back what fails. In Pi, a 4B model solved **25 of 55** small tasks this way in both rounds. Alone it solved 18 and 2. In OpenCode it solved 22 of 33 and 2 alone, but one of six projects lost something that had worked before. So commit your work first, leave the files alone while it runs and check the result. It also takes longer. [How we tested](docs/results.md#models-on-your-own-computer)

### Programs that testers preferred

Two AI testers compared programs for [12 requests](docs/results.md#new-programs) without knowing who had made them. They preferred the ones made with Forkwing **17 times out of 24** over those from Claude Code alone. We have improved the instructions since, but haven’t [repeated this comparison](docs/results.md#new-programs).

### Do I need it if I have Ultracode?

[Ultracode](https://code.claude.com/docs/en/workflows) is made for big jobs in Claude Code. For a normal list Forkwing solved as many tasks for about a third of the price. You can also install it in Codex, OpenCode and Pi, and its final test shows which failures are new.

## When you will not notice a difference

- For one small change, just ask your agent. You don’t need Forkwing.
- On the 20 tasks Claude Code alone solved slightly more. We knew these tasks from earlier tests, and prices vary from run to run.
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

**Do you run an AI model on your own computer?** Install Forkwing for Pi or OpenCode and ask as usual. With a list of tasks it picks the guided way for small models by itself. [Set it up](docs/install.md#run-with-a-local-model)

## Learn more

[Install guide](docs/install.md) · [How it works](docs/how-it-works.md) · [Test results](docs/results.md) · [What your agent reads](skills/forkwing/SKILL.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)

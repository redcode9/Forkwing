<h1><img src="https://raw.githubusercontent.com/redcode9/Forkwing/0c5d76603846144780a04404375233f09d2f9d120e249b34026f81a5cb2a4b93/docs/assets/logo.svg" width="640" alt="Forkwing"></h1>

[![npm version](https://img.shields.io/npm/v/forkwing?logo=npm&label=npm&color=555)](https://www.npmjs.com/package/forkwing) [![Tests on main](https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&label=tests&color=555)](https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain)

**Several agents, one repository. Who edits which file, and is the work really done?**

Forkwing is a skill for Codex, Claude Code, OpenCode and Pi. Hand your agent a list of tasks. The skill tells it to start one agent per separate task and to give tasks that share a file to the same agent. Then one command repeats all their tests and names only the failures that your old code didn't have.

<img src="https://raw.githubusercontent.com/redcode9/Forkwing/0c5d76603846144780a04404375233f09d2f9d120e249b34026f81a5cb2a4b93/docs/assets/tickets.svg" width="640" alt="Illustration of six tickets in one repository. Four agents take one ticket each, in separate files. A fifth agent takes the two tickets that change orders.py. When the agents report, the lead runs the tests. One of nine fails, because a regular user can download the export. After the fix, all nine pass and one diff in five files remains.">

The edits in this illustration are prepared. The tests and the diff are real, and you can [run them](docs/assets/replay.md#six-tickets).

## Install

Run the line for your agent in your project. You need Node.js 20+.

This page describes version 1.8.0. If the npm badge above still shows an older one, write `npx redcode9/Forkwing#v1.8.0` instead of `npx forkwing@latest`.

**Claude Code** · `npx forkwing@latest --agent claude-code`

**Codex** · `npx forkwing@latest`

**OpenCode** · `npx forkwing@latest --agent opencode`

**Pi** · `npx forkwing@latest`, then trust the project

<details>
<summary>What does it add?</summary>

One folder with 15 text files and one script that runs your tests. It leaves global settings alone and refuses to overwrite an existing copy. In a fresh session your agent should list `forkwing` among its project skills. If it doesn't, check that this file exists.

- **Claude Code** · `.claude/skills/forkwing/SKILL.md`
- **Codex** · `.agents/skills/forkwing/SKILL.md`
- **OpenCode** · `.opencode/skills/forkwing/SKILL.md`
- **Pi** · `.agents/skills/forkwing/SKILL.md`, the same folder as Codex

[Upgrade or remove](docs/install.md#upgrade-or-remove) · [Install offline](docs/install.md#offline-or-git-installation) · [Troubleshooting](docs/install.md#check-the-installation)

</details>

## Try it on your last commit

Start a fresh session and paste this.

```text
Use Forkwing to check my last commit.
Don't change any files.
What must this change refuse?
Try it and show me the result.
List the commands you ran and
anything you couldn't verify.
```

Look for a request or input that should fail, the command that tried it and the actual result. Your model does the work, so trust the output of the commands over the summary.

## The export worked, and it leaked

Take the export ticket. An admin gets the file and a regular user sees no link, so it looks finished. When a change touches access, money or stored data, the skill asks for one more test.

<img src="https://raw.githubusercontent.com/redcode9/Forkwing/0c5d76603846144780a04404375233f09d2f9d120e249b34026f81a5cb2a4b93/docs/assets/refused.svg" width="640" alt="Animated replay. An admin downloads the CSV export and a regular user sees no link, so both checks pass. Forkwing's instruction reads: also test what must be refused. A regular user then opens the URL and gets 200 with two orders. After the fix, the same request returns 403 Forbidden.">

**Check it without a model.** You need Git and Python 3.11+.

```sh
git clone https://github.com/redcode9/Forkwing
cd Forkwing
python3.11 -m bench.demo.review
```

```text
CSV export
  quick check passed, review approved
Heading typo
  quick check passed, review approved
CSV export open to everyone
  quick check passed, review blocked
  because a regular user got the orders
CSV export with a renamed column
  quick check passed, review blocked
  because the columns are wrong
CSV export plus an unrelated file
  quick check passed, review blocked
  because a file outside the task changed
```

We wrote these five changes, three of them wrong on purpose. The quick check only looks at the heading or the admin's download. The review adds [four outside checks](bench/demo/check.py) and compares the changed files with the task. [Read the code](bench/demo/review.py)

## When it helps, and when it doesn't

**Ten tickets in one session.** We gave Claude Code with Haiku 5.5 two groups of ten real Ansible tickets. No version of Forkwing had seen them. Hidden tests scored the result.

| Workflow | Solved | Left clean | Minutes | Tokens | Cost |
|---|---:|---:|---:|---:|---:|
| Agent alone | 20 of 20 | 15 of 20 | 9 | 18.5M | $0.61 |
| **Forkwing** | **20 of 20** | **18 of 20** | **12** | **20.1M** | **$0.61** |
| Superpowers 7.1.0 | 20 of 20 | 19 of 20 | 11 | 20.1M | $0.65 |
| agent-skills 0.6.21 | 19 of 20 | 18 of 20 | 11 | 28.9M | $1.05 |
| compound-engineering 3.41.0 | 19 of 20 | 19 of 20 | 23 | 19.4M | $3.21 |
| Forkwing 1.7.0 | 20 of 20 | 19 of 20 | 38 | 38.1M | $4.13 |
| mattpocock/skills 1.3.2 | 19 of 20 | 19 of 20 | 54 | 49.6M | $2.61 |

"Left clean" means that the touched tests pass on the code as the agent left it. One session of Forkwing 1.7.0 and one of compound-engineering also used Sonnet 5.6, which raised their cost. We called Forkwing by name. Superpowers and agent-skills had to start by themselves, as they are meant to. This version takes a third of the time of 1.7.0. It is level with Superpowers, and two groups are too few to rank anyone. [Rules, limits and every run](docs/backlog-check.md#third-result-much-faster-than-170-level-with-superpowers)

**Three or four tickets in one repository.** With Sonnet 5.6 all three workflows solved 13 of 13 tickets in four sessions and broke no test. Only Forkwing started agents.

| Workflow | Minutes | Tokens | Cost |
|---|---:|---:|---:|
| **Forkwing** | **9** | **4.7M** | **$3.22** |
| Agent alone | 21 | 7.8M | $3.47 |
| Superpowers 7.1.0 | 26 | 9.2M | $3.69 |

We called Forkwing by name and ran each group of tickets once, in Ansible only. Most of these tickets appeared in our earlier checks, so this needs a repeat on new ones. [Rules, limits and every run](docs/shared-check.md#result-forkwing-was-faster-and-used-fewer-tokens)

**For one clear task, your agent alone is enough.** The skill says so too. It tells the agent to make the change, test it and stop. Sonnet 5.6 solved 20 of 20 single tasks alone, with Superpowers and with Forkwing installed, which never loaded. Alone it used the fewest tokens. [Every run](docs/real-bugs.md#third-set-swe-bench-pro)

It didn't rescue a small local model either. Asked for the export, Qwen3 4B changed nothing on its own and broke the file with Forkwing. [Watch both runs, 68 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/4f7065fbad5f406540f3c1c18d0634d8d62a90d12bbb6ad224f5c8eb810da13c/docs/assets/local-pair.mp4) · [Read the records](docs/local-pair.md)

We have not shown that Forkwing beats Superpowers or Oh My OpenAgent. [What we must show first](docs/comparison.md)

Agents start only if your host supports them and you allow it, and at most ten run at once. Pi has none built in, so there the tasks run one after the other. [What was tested on each host](docs/compatibility.md)

## Go further

- [Read the whole skill](skills/forkwing/SKILL.md)
- [Resume interrupted work](skills/forkwing/references/recovery.md)
- [Move from Superpowers or Oh My OpenAgent](skills/forkwing/references/migration.md)
- [Use local models](skills/forkwing/references/local-models.md)
- [Add the optional Python helpers](docs/install.md#optional-helpers)

[Measurements](docs/experiments.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

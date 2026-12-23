<h1><img src="docs/assets/logo.svg" width="640" alt="Forkwing"></h1>

[![npm version](https://img.shields.io/npm/v/forkwing?logo=npm&label=npm&color=555)](https://www.npmjs.com/package/forkwing) [![Tests on main](https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&label=tests&color=555)](https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain)

**Several agents, one repository. Who edits which file, and is the work really done?**

Forkwing is a skill for Codex, Claude Code, OpenCode and Pi. Hand your agent a list of tasks. The skill tells it to start one agent per separate task and to give tasks that share a file to the same agent. Then one command repeats all their tests and names only the failures that your old code didn't have.

<img src="docs/assets/tickets.svg" width="640" alt="Illustration of six tickets in one repository. Four agents take one ticket each, in separate files. A fifth agent takes the two tickets that change orders.py. When the agents report, the lead runs the tests. One of nine fails, because a regular user can download the export. After the fix, all nine pass and one diff in five files remains.">

The edits in this illustration are prepared. The tests and the diff are real, and you can [run them](docs/assets/replay.md#six-tickets).

## Install

Run the line for your agent in your project. You need Node.js 20+.

**Claude Code** · `npx forkwing@latest --agent claude-code`

**Codex** · `npx forkwing@latest`

**OpenCode** · `npx forkwing@latest --agent opencode`

**Pi** · `npx forkwing@latest`, then trust the project

<details>
<summary>What does it add?</summary>

One folder with 15 text files and one short script that runs your tests. It leaves global settings alone and refuses to overwrite an existing copy. In a fresh session your agent should list `forkwing` among its project skills. If it doesn't, check that this file exists.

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

<img src="docs/assets/refused.svg" width="640" alt="Animated replay. An admin downloads the CSV export and a regular user sees no link, so both checks pass. Forkwing's instruction reads: also test what must be refused. A regular user then opens the URL and gets 200 with two orders. After the fix, the same request returns 403 Forbidden.">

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

<!-- results -->

**For one clear task, your agent alone is enough.** The skill says so too. It tells the agent to make the change, test it and stop. We gave Claude Code with Sonnet 5.6 the same 20 clear tasks in three setups, once each.

| Setup | Solved | Mean tokens |
|---|---:|---:|
| Agent alone | 20 of 20 | 426,172 |
| Forkwing installed | 20 of 20 | 523,239 |
| Superpowers 7.1.0 | 20 of 20 | 654,509 |

Forkwing never loaded in these runs, so they don't show what it adds. [Every run](docs/real-bugs.md#third-set-swe-bench-pro)

It didn't rescue a small local model either. Asked for the export, Qwen3 4B changed nothing on its own and broke the file with Forkwing. [Watch both runs, 68 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/4f7065fbad5f406540f3c1c18d0634d8d62a90d12bbb6ad224f5c8eb810da13c/docs/assets/local-pair.mp4) · [Read the records](docs/local-pair.md)

We have not shown that Forkwing beats an agent alone or another workflow. [What we must show first](docs/comparison.md)

Agents start only if your host supports them and you allow it, and at most ten run at once. Pi has none built in, so there the tasks run one after the other. [What was tested on each host](docs/compatibility.md)

## Go further

- [Read the whole skill](skills/forkwing/SKILL.md)
- [Resume interrupted work](skills/forkwing/references/recovery.md)
- [Move from Superpowers or Oh My OpenAgent](skills/forkwing/references/migration.md)
- [Use local models](skills/forkwing/references/local-models.md)
- [Add the optional Python helpers](docs/install.md#optional-helpers)

[Measurements](docs/experiments.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

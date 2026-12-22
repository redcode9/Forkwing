# Forkwing

[![npm version](https://img.shields.io/npm/v/forkwing?logo=npm&label=npm&color=555)](https://www.npmjs.com/package/forkwing) [![Tests on main](https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&label=tests&color=555)](https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain)

**The new export works for admins. Can everyone else download it too?**

Forkwing is a skill for Codex, Claude Code, OpenCode and Pi. When a change touches access, money or stored data, it tells your agent to also test what must be refused. When work is too big for one session, it tells the agent which parts to hand to subagents and who may edit each file.

```sh
npx forkwing@latest
```

Run it in your project with Node.js 20+. For Claude Code add `--agent claude-code`, for OpenCode `--agent opencode`.

<img src="docs/assets/refused.svg" width="640" alt="Animated replay. An admin downloads the CSV export and a regular user sees no link, so both checks pass. Forkwing's instruction reads: also test what must be refused. A regular user then opens the URL and gets 200 with two orders. After the fix, the same request returns 403 Forbidden.">

This is a scripted example that calls a small demo app. [Run it yourself](#check-our-example) or [read the line in the skill](skills/forkwing/SKILL.md#clear-work-just-do-it).

## Try it on your last commit

**1. Install it for your agent**

**Codex** · `npx forkwing@latest`

**Claude Code** · `npx forkwing@latest --agent claude-code`

**OpenCode** · `npx forkwing@latest --agent opencode`

**Pi** · `npx forkwing@latest`, then trust the project

**2. Start a fresh session and paste this**

```text
Use Forkwing to check my last commit.
Don't change any files.
What must this change refuse?
Try it and show me the result.
List the commands you ran and
anything you couldn't verify.
```

**3. Read the evidence**

Look for a request or input that should fail, the command that tried it and the actual result. The skill tells the agent never to report success while a required check is missing or failed. Your model still does the work, so trust the output of the commands over the summary.

<details>
<summary>What did the installer add?</summary>

One folder with 14 text files. It leaves global settings alone and refuses to overwrite an existing copy. Your agent should list `forkwing` among its project skills. If it doesn't, check that this file exists.

- **Codex** · `.agents/skills/forkwing/SKILL.md`
- **Claude Code** · `.claude/skills/forkwing/SKILL.md`
- **OpenCode** · `.opencode/skills/forkwing/SKILL.md`
- **Pi** · `.agents/skills/forkwing/SKILL.md`, the same folder as Codex

[Upgrade or remove](docs/install.md#upgrade-or-remove) · [Install offline](docs/install.md#offline-or-git-installation) · [Troubleshooting](docs/install.md#check-the-installation)

</details>

## When the change needs two agents

Say the export needs an API and a download button. If they live in separate files, two subagents can take one each. If both need `orders.py`, the lead makes one change, verifies it and then makes the other.

<img src="docs/assets/ownership.svg" width="640" alt="Animated replay of two plans. With separate files, subagent 1 edits api/export.py and subagent 2 edits ui/export.ts. When both changes need orders.py, the lead edits the API, verifies it and only then starts the UI.">

Subagents need a host that supports them, your permission and a separate checkout for each writer. Without those, one agent writes at a time. Pi has no built-in agents, so everything stays in one session there. [How the lead decides](docs/how-it-works.md) · [Replay both plans](docs/assets/replay.md#file-ownership)

## Check our example

You need Git and Python 3.11+. No model, account or API key.

```sh
git clone https://github.com/redcode9/Forkwing
cd Forkwing
python3.11 -m bench.demo.review
```

```text
csv self True packet True
typo self True packet True
authorization bypass self True packet False
stale CSV API contract self True packet False
out-of-scope edit self True packet False
```

We wrote these five changes, three of them wrong on purpose. `self` is a narrow check that passes all five. `packet` is the review after independent checks and a look at the changed files. It blocks the leaking export, a renamed CSV column and an unrelated file. [Read the code](bench/demo/review.py) · [See the diff and tests](bench/demo/README.md#inspect-a-local-review-packet)

## When you don't need it

We gave Claude Code with Sonnet 5.6 the same 20 clear tasks in three setups, once each.

| Setup | Solved | Mean tokens |
|---|---:|---:|
| Agent alone | 20 of 20 | 426,172 |
| Forkwing installed | 20 of 20 | 523,239 |
| Superpowers 7.1.0 | 20 of 20 | 654,509 |

**For a clear task that fits one session, your agent alone is enough.** Forkwing never loaded in these runs, so they don't show what it adds. [Every run](docs/real-bugs.md#third-set-swe-bench-pro)

It didn't rescue a small local model either. Asked for the export, Qwen3 4B changed nothing on its own and broke the file with Forkwing. [Watch both runs, 68 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/4f7065fbad5f406540f3c1c18d0634d8d62a90d12bbb6ad224f5c8eb810da13c/docs/assets/local-pair.mp4) · [Read the records](docs/local-pair.md)

We have not shown that Forkwing beats an agent alone or another workflow. [What we must show first](docs/comparison.md)

## Go further

- [Resume interrupted work](skills/forkwing/references/recovery.md)
- [Move from Superpowers or Oh My OpenAgent](skills/forkwing/references/migration.md)
- [Use local models](skills/forkwing/references/local-models.md)
- [Add the optional Python helpers](docs/install.md#optional-helpers)
- [See what was tested on each host](docs/compatibility.md)

[Measurements](docs/experiments.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)

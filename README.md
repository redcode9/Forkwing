<h1 align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/9e075fddd75d90a1027d2699e5fa9cabc8715fc91f887587b6477fd3d29b1c4c/docs/assets/forkwing.png" width="720" alt="Forkwing"></h1>

<p align="center">
  <a href="https://www.npmjs.com/package/forkwing"><img src="https://img.shields.io/npm/v/forkwing?logo=npm&amp;label=npm&amp;color=cb3837" alt="npm version"></a>
  <a href="https://github.com/redcode9/Forkwing/releases/latest"><img src="https://img.shields.io/github/v/release/redcode9/Forkwing?logo=github&amp;label=release&amp;color=7164da" alt="GitHub release"></a>
  <a href="https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain"><img src="https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&amp;label=tests&amp;logo=githubactions" alt="Tests on main"></a>
  <a href="https://nodejs.org/en/download"><img src="https://img.shields.io/badge/Node.js-20%2B-43853d?logo=nodedotjs&amp;logoColor=white" alt="Installer requires Node.js 20+"></a>
  <a href="https://github.com/redcode9/Forkwing/blob/main/docs/install.md"><img src="https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&amp;logoColor=white" alt="Optional helpers require Python 3.11+"></a>
  <a href="https://buymeacoffee.com/redcode9"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?logo=buymeacoffee&amp;logoColor=black" alt="Buy Me a Coffee"></a>
</p>

**One prompt for the whole change. One diff to review.**

Forkwing is a skill for Codex, Claude Code, OpenCode and Pi. It helps your lead agent decide when to spawn subagents, which files each can edit and how to test their work together. You get the patch, the checks that ran and the risks that remain.

A small, clear change needs no ceremony. The skill tells the agent to make it, test it and stop.

Run one command in your project with Node.js 20+.

**Codex** · `npx forkwing@latest`

**Claude Code** · `npx forkwing@latest --agent claude-code`

**OpenCode** · `npx forkwing@latest --agent opencode`

**Pi** · `npx forkwing@latest`, then trust the project. Pi has no built-in agents, so Forkwing works in one session there.

## One issue, two subagents

Start a fresh session and ask your agent to try this on an orders dashboard.

> Use Forkwing to add an admin-only CSV export. Use subagents for independent edits. Test the download and a direct request from a regular user. Show the diff, the commands you ran and anything you couldn't verify.

With isolated workspaces and permission to delegate, Forkwing’s plan calls for two subagents. **One builds the API. The other adds the download button.** You don’t have to write two prompts or coordinate their edits.

![The lead uses Forkwing to plan two subagents for independent API and UI files. If both need orders.py, the lead edits it alone and verifies the API before starting the UI.](https://raw.githubusercontent.com/redcode9/Forkwing/9e075fddd75d90a1027d2699e5fa9cabc8715fc91f887587b6477fd3d29b1c4c/docs/assets/file-ownership.gif)

**What if both changes touch `orders.py`?** The lead keeps both edits and verifies the API before changing the UI. [Replay the planner decisions](docs/assets/replay.md#file-ownership). The animation illustrates the plan. In a [scripted Codex check](docs/two-workers.md), the host started two distinct child threads for separate files and none for the shared file.

## Would you merge a working download button?

Both versions in this example hide the button. Both let the admin download the CSV. **One still gives a regular user every order.**

[![Before the fix, GET /orders.csv returns two orders to a regular user. After the fix, the same request returns 403 Forbidden.](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.png)](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.mp4)

[▶ Watch the permission check · 19 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.mp4) · [Inspect the patch and tests](bench/demo/README.md#inspect-a-local-review-packet)

Forkwing collects the diff, checks, risks and rollback instructions in a [private review packet](skills/forkwing/references/review-helpers.md#keep-the-review-local). In five synthetic examples, the packet used the supplied review and test results to block the exposed endpoint, a stale CSV header and an unrelated edit. The valid export and the one-line typo passed.

## What happened with a local coding model?

[▶ Watch OpenCode with and without Forkwing · 68 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/4f7065fbad5f406540f3c1c18d0634d8d62a90d12bbb6ad224f5c8eb810da13c/docs/assets/local-pair.mp4) · [Inspect the runs and replay them](docs/local-pair.md)

We gave Qwen3 4B the same export request in two fresh sessions. **Neither delivered it.** The native run left the file unchanged. With Forkwing, the model overwrote it with a fragment that Python could not load.

Both also missed a typo. When we named `orders.py` in both prompts, only the Forkwing run fixed the heading. It took 5.16 seconds longer and used 7,169 more reported tokens. This replay uses measured tool requests and independent checks. Both sessions had file tools, with shell access and delegation disabled.

**What changed since?** We [repeated the tasks with two local models](docs/checked-edits.md). The new review check caught both broken Python fragments. A separate application test caught a CSV change that parsed correctly but failed all four checks.

## Check your installation

Open the project file for your host and look for `name: forkwing`. In a fresh session, ask the agent to list its project skills.

- **Codex** · `.agents/skills/forkwing/SKILL.md`
- **Claude Code** · `.claude/skills/forkwing/SKILL.md`
- **OpenCode** · `.opencode/skills/forkwing/SKILL.md`
- **Pi** · `.agents/skills/forkwing/SKILL.md`, the same folder as Codex

The installer adds 14 files, leaves global settings alone and refuses to overwrite an existing skill. The Python tools mentioned below are optional. Add them with `npx forkwing@latest add-helpers`. Your host controls permissions, models and workers. A small typo can stay with the lead.

[Upgrade or remove](docs/install.md#upgrade-or-remove) · [Install offline](docs/install.md#offline-or-git-installation) · [Troubleshooting](docs/install.md#check-the-installation) · [Host support](docs/compatibility.md)

## Coming from Superpowers or Oh My OpenAgent?

The optional [migration helper](skills/forkwing/references/migration.md) lists your open tasks, permission settings and test commands. It edits none of your files. Preview it first, and undo it if you switch back. Your later edits stay.

## What happens if you edit orders.py during a review?

The optional [recovery command](skills/forkwing/references/recovery.md#resume-a-reviewed-commit-in-isolation) checks the source again before selecting a reviewed checkout. If you have a draft, it stops and returns the proposed diff. Your draft stays in place. If the check passes, you get a separate directory to inspect.

[See what survived six interruptions](docs/journal.md#crash-matrix) · [Run the installed command test](tests/integration/test_integrate.py)

## Did the timeout count?

The first access check timed out. The retry passed. Counting only the successful attempt would leave out part of the work.

[![The example ledger counts 15 input and six output tokens across three calls, including the timed-out attempt.](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.png)](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.mp4)

[▶ Remove one event and replay · 14 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.mp4) · [Read the ledger format](docs/ledger.md)

The optional Python helper reports **unknown** when the evidence is incomplete. You supply the ledger. Forkwing does not collect usage automatically.

## Which local model is actually loaded?

With two local models installed, we unloaded one and asked Forkwing again. It identified the remaining instance on Ollama, LM Studio and llama.cpp. [Reproduce the server checks](docs/local-probe.md).

The optional [local recommendation](skills/forkwing/references/local-models.md#request-a-recommendation) needs verified identity, permission, memory and context. It can decline to choose. Your host enforces the network and spending limits.

## Reproduce the walkthroughs

From a Forkwing checkout with Python 3.11+ and Git, run

```sh
python3.11 -m bench.demo.readme
```

The [three illustrations](docs/assets/replay.md) use the planner output, application responses and a synthetic trace. They show how the workflow behaves. No model credentials are needed.

<details>
<summary>How does Forkwing compare with Superpowers and Oh My OpenAgent?</summary>

| Workflow | How it organizes a change |
|---|---|
| Forkwing | The lead checks dependencies and file ownership before assigning work. It can keep a small change local. |
| [Superpowers 7.1.0](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195#the-basic-workflow) | An approved plan can run inline with a final review or through fresh subagents with per-task reviews. |
| [Oh My OpenAgent 5.1.172](https://github.com/code-yeongyu/oh-my-openagent/tree/3b7f0196ad29d69bebef773d7a0b7a401be8ba4e) | Its `mass ulw` workflow builds an agent graph. The available tools and roles vary by edition. |

We gave Claude Code with Sonnet 5.6 the same [20 tasks from a public benchmark](docs/real-bugs.md#third-set-swe-bench-pro), once per setup.

| | Agent alone | Forkwing installed | Superpowers 7.1.0 |
|---|---:|---:|---:|
| Solved | 20 | 20 | 20 |
| Mean tokens | 426,172 | 523,239 | 654,509 |

**For clear tasks that one agent can finish, you do not need a workflow.** Forkwing never loaded in these runs, so they say nothing about delegated work. We have not compared Oh My OpenAgent with a paid model. Our [comparison protocol](docs/comparison.md) sets what we must show before we claim an advantage. We have not shown it.

</details>

[Local models](skills/forkwing/references/local-models.md) · [Measurements](docs/experiments.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE)

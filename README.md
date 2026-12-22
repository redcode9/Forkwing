# Forkwing

**Give your coding agent an issue. Get back a diff you can check.**

Forkwing helps Codex, Claude Code and OpenCode decide when to split the work, who can edit each file and what to test before you merge.

In your project with Node.js 20+, choose one command.

**Codex** · `npx forkwing@latest`

**Claude Code** · `npx forkwing@latest --agent claude-code`

**OpenCode** · `npx forkwing@latest --agent opencode`

![Forkwing proposes two workers for independent files. When both edits touch orders.py, the UI waits until the API change is verified.](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/file-ownership.gif)

*Planner replay · Two independent edits can run together. Two writers for the same file take turns.* [See the inputs](docs/assets/replay.md#file-ownership)

## Try it on a real issue

> Use Forkwing to add an admin-only CSV export to the orders dashboard. Test the download and a direct request from a regular user. Show the diff, the commands you ran and anything you couldn't verify.

Both versions in this example hide the button. Both let the admin download the CSV. **One still gives a regular user every order.**

[![Before the fix, GET /orders.csv returns two orders to a regular user. After the fix, the same request returns 403 Forbidden.](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.png)](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.mp4)

[▶ Watch the permission check · 19 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.mp4) · [Inspect the patch and tests](bench/demo/README.md#inspect-a-local-review-packet)

Forkwing collects the diff, checks, risks and rollback instructions in a [private review packet](skills/forkwing/references/verification.md#keep-the-review-local). In five synthetic examples, the packet blocked the exposed endpoint, a stale CSV header and an unrelated edit. The valid export and the one-line typo passed.

## Check your installation

Open the project file for your host and look for `name: forkwing`. In a fresh session, ask the agent to list its project skills.

- **Codex** · `.agents/skills/forkwing/SKILL.md`
- **Claude Code** · `.claude/skills/forkwing/SKILL.md`
- **OpenCode** · `.opencode/skills/forkwing/SKILL.md`

The installer leaves global settings alone and refuses to overwrite an existing skill. Your host controls permissions, models and workers. A small typo can stay with the lead.

[Upgrade or remove](docs/install.md#upgrade-or-remove) · [Install offline](docs/install.md#offline-or-git-installation) · [Troubleshooting](docs/install.md#check-the-installation) · [Host support](docs/compatibility.md)

## What happens if you edit orders.py during a review?

The optional [recovery command](skills/forkwing/references/recovery.md#resume-a-reviewed-commit-in-isolation) checks the source again before selecting a reviewed checkout. If you have a draft, it stops and returns the proposed diff. Your draft stays in place. If the check passes, you get a separate directory to inspect.

[See what survived six interruptions](docs/journal.md#crash-matrix) · [Run the installed command test](tests/integration/test_integrate.py)

## Did the timeout count?

The first access check timed out. The retry passed. Counting only the successful attempt would leave out part of the work.

[![The example ledger counts 15 input and six output tokens across three calls, including the timed-out attempt.](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.png)](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.mp4)

[▶ Remove one event and replay · 14 seconds](https://raw.githubusercontent.com/redcode9/Forkwing/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/timeout.mp4) · [Read the ledger format](docs/ledger.md)

The optional Python helper reports **unknown** when the evidence is incomplete. You supply the ledger. Forkwing does not collect usage automatically.

## What does the next reviewer need?

For the CSV change, a reviewer might need the shared order type and the test for direct downloads. Forkwing can [suggest direct imports](skills/forkwing/references/repository.md#javascript-and-typescript-suggestions) and [carry pending checks into a fresh session](docs/session.md). A changed file invalidates the handoff.

In a [small replay](docs/context-study.md), static selection missed a dynamically loaded plugin. The check failed until a follow-up read supplied it.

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

No matched live trials have been recorded. Our [comparison protocol](docs/comparison.md) measures acceptance, tokens per success, time, cost and conflicts on the same work.

</details>

[Local models](skills/forkwing/references/local-models.md) · [Measurements](docs/experiments.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE)

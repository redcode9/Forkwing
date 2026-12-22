# Forkwing

**Split the work. Verify the whole change.**

Forkwing helps Codex, Claude Code and OpenCode decide when to work alone, when to delegate and which checks to run before merging. It uses your existing models and permissions.

[Install](#install) · [Watch the 15-second demo](https://raw.githubusercontent.com/redcode9/Forkwing/v1.2.0/docs/assets/forkwing-demo.mp4) · [Benchmarks](docs/experiments.md)

![A CSV export splits into two edits, checks both user roles and shows measured second-read bytes.](https://raw.githubusercontent.com/redcode9/Forkwing/v1.2.0/docs/assets/forkwing-demo.gif)

## Install

Run one command in the project directory with Node.js 20+. The installer preserves existing installations and leaves global settings alone.

| Agent | Command |
|---|---|
| Codex | `npx forkwing@latest` |
| Claude Code | `npx forkwing@latest --agent claude-code` |
| OpenCode | `npx forkwing@latest --agent opencode` |

Open the project and ask your agent to use Forkwing. No separate API key is needed. The optional Python 3.11+ helper checks plans, prepares assignments and extracts failures from logs.

[Supported hosts](docs/compatibility.md) · [Upgrade or install offline](docs/install.md) · [Download v1.2.0](https://github.com/redcode9/Forkwing/releases/tag/v1.2.0)

## Example · Who can download the CSV?

> $forkwing Add a CSV export to the orders dashboard. Only admins may download it. Test the button and the endpoint separately.

| Step | What the lead does |
|---|---|
| Agree on the contract | Define the columns, permission rule and expected denial. |
| Split the work | Assign the endpoint and dashboard to separate writers only when their workspaces are isolated. Keep a shared file under one writer. |
| Verify the result | Check the admin download and the direct request by a regular user. Report what passed, failed or could not run. |

For a typo, the lead can edit and test directly. [See the scheduling decision locally](docs/how-it-works.md#see-the-decision-locally) or [inspect the native worker exercise](docs/validation.md).

## Model support

- **Local models.** When permitted, Forkwing matches the exact model your agent reports against Ollama, LM Studio or llama.cpp. Smaller reported context windows get shorter initial excerpts. The catalog stays local. [Try discovery](skills/forkwing/references/local-models.md).
- **Claude Opus 5.6 and Sonnet 5.6.** Forkwing recognizes both official Claude Platform IDs. It keeps existing verification rules until matched trials support a change. [How calibration works](docs/calibration.md).

## How much context travels twice?

On two public release pairs, the helper read and hashed each requested file again. It reused content the caller still held. All 39 included Python files matched the new versions byte for byte. One Click file exceeded 64 KiB.

![Flask fell from 354,767 to 142,420 bytes on the second exchange. Click fell from 260,056 to 53,573 bytes.](https://raw.githubusercontent.com/redcode9/Forkwing/v1.2.0/docs/assets/context-replay.png)

These are request and response bytes. Savings depend on what changed. Hashes [increased traffic on short files](docs/results.md#incremental-context). Model token and cost savings remain unmeasured.

## Forkwing, Superpowers and Oh My OpenAgent

| Workflow | How it organizes a change |
|---|---|
| Forkwing | The lead checks dependencies and file ownership before assigning work. It can keep a small change local. |
| [Superpowers 7.1.0](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195#the-basic-workflow) | An approved plan can run inline with a final review or through fresh subagents with per-task reviews. |
| [Oh My OpenAgent 5.1.172](https://github.com/code-yeongyu/oh-my-openagent/tree/3b7f0196ad29d69bebef773d7a0b7a401be8ba4e) | Its `mass ulw` workflow builds an agent graph. The available tools and roles vary by edition. |

**Which one solves more tasks?** No matched live runs have been recorded yet. Our [comparison protocol](docs/comparison.md) measures acceptance, tokens per success, time, cost and conflicts on the same work.

<details>
<summary>Reproduce the offline checks</summary>

Use Python 3.11, Git and Node.js 24 from a checkout.

```sh
npm test
python3.11 -m unittest discover -s tests
python3.11 bench/compact.py
python3.11 bench/compare.py --dry-run
```

The last command prints the schedule. To repeat the public source comparison, run `python3.11 bench/public_context.py` with network access. No model credentials are needed.

</details>

[Reproduce the results](docs/results.md) · [Native worker exercise](docs/validation.md) · [Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · Created by [redcode9](https://github.com/redcode9)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=flat&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

# Forkwing

**Hiding the export button is only half the fix. Can a regular user still download the CSV?**

Forkwing is a project skill for Codex, Claude Code and OpenCode. It helps your agent split changes safely, test the result and tell you which checks it skipped. A one-line typo stays with the lead.

## Install

Run one command in your project with Node.js 20+. Open the file in the last column and check for `name: forkwing`. Existing installations and global settings stay untouched.

| Agent | Run in the project | Check this file |
|---|---|---|
| Codex | `npx forkwing@latest` | `.agents/skills/forkwing/SKILL.md` |
| Claude Code | `npx forkwing@latest --agent claude-code` | `.claude/skills/forkwing/SKILL.md` |
| OpenCode | `npx forkwing@latest --agent opencode` | `.opencode/skills/forkwing/SKILL.md` |

[Upgrade or install offline](docs/install.md) · [Permissions and troubleshooting](docs/install.md#check-the-installation) · [Host support](docs/compatibility.md)

## Try it on an orders dashboard

> Use Forkwing to add a CSV export for admins only. Test the download and a direct request from a regular user. Show the diff, the commands you ran and anything you couldn't verify.

Expect the agent to confirm the export columns, check whether the API and UI can be edited independently, then show evidence for both roles. A passing button test leaves the direct request open.

| Request | Expected result |
|---|---|
| Admin clicks **Download** | CSV with the agreed columns and rows |
| Regular user opens the dashboard | No export button |
| Regular user calls the endpoint directly | Access denied, no order data |

![Illustration of the CSV task splitting into API and dashboard edits, then checking both roles.](https://raw.githubusercontent.com/redcode9/Forkwing/v1.2.0/docs/assets/forkwing-demo.gif)

[Run the CSV and typo checks](bench/demo/README.md) · [Watch the 15-second illustration](https://raw.githubusercontent.com/redcode9/Forkwing/v1.2.0/docs/assets/forkwing-demo.mp4) · [Replay the scheduling decision without a model](docs/how-it-works.md#see-the-decision-locally)

In a [separate access-control exercise](docs/validation.md), the original code failed a blank-caller check. The integrated patch passed ten assertions. This single synthetic example gives no estimate of success on other projects.

## Would the patch pass review?

From a Forkwing checkout, run `python3.11 -m bench.demo.review`. The admin received HTTP 200 even when the regular user could download the CSV. The external checks caught that bug and a stale column name. The diff check caught an unrelated file. The valid CSV and typo edits passed. [Inspect the five synthetic controls](bench/demo/README.md#inspect-a-local-review-packet).

For your own issue, use [intake](skills/forkwing/references/planning.md#from-an-issue-to-a-check) to record permissions and checks. The [review command](skills/forkwing/references/verification.md#keep-the-review-local) builds a private packet from two commits. The lead supplies verified results and a separate review. Nothing is posted to a pull request.

## What happened after a timeout?

With Python 3.11+, replay a [sample run](tests/fixtures/ledger.json) from a Forkwing checkout.

```sh
python3.11 skills/forkwing/scripts/forkwing.py explain < tests/fixtures/ledger.json
```

Call 2 times out. Call 3 retries and passes the access check. The three synthetic receipts total 21 tokens. Remove an event and the total becomes unknown. The [ledger guide](docs/ledger.md) explains how to supply your own records. Forkwing does not automatically collect host usage.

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

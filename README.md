<img src="docs/assets/forkwing.png" alt="Forkwing" width="240">

# Forkwing

**Should your coding agent make the change itself or bring in another worker?** Forkwing is a project skill for Codex, Claude Code and OpenCode. It helps the lead decide based on the files involved, the cost of coordination and the checks needed before merging.

| Change | How Forkwing handles it |
|---|---|
| Fix a typo | The lead edits the file and runs a focused check. |
| Add a dashboard button and an API endpoint | Agree on the interface first. Split the work when permissions and isolated workspaces allow it. |
| Two fixes touch the same file | Keep one writer. Give a reviewer a separate question to check. |
| A patch only partly applies | Stop automatic retries and inspect the working tree before continuing. |

Your coding agent supplies the models, tools and permissions. Forkwing needs no separate API key.

## Try it in Codex

From your project directory, run the [npm installer](https://www.npmjs.com/package/forkwing) with Node.js 20+.

```sh
npx forkwing@latest
```

This installs the skill in `.agents/skills/forkwing` and leaves existing files alone. Open the project in Codex and ask for a change.

> $forkwing Add a CSV export to the orders dashboard. Only admins may download it. Test both an admin and a regular user.

![The orders export splits into API and dashboard work, then rejoins for permission tests.](docs/assets/orders.png)

1. **Agree on the contract.** Define the CSV columns and who can download the file.
2. **Choose who edits what.** With permission and isolated workspaces, one worker can build the endpoint while another adds the button. Otherwise the lead keeps the edits sequential.
3. **Check the result.** Download as an admin, then call the endpoint directly as a regular user. Hiding the button alone would leave the data exposed.

## Use another host

| Host | Install in the project | Verified locally |
|---|---|---|
| Claude Code | `npx forkwing@latest --agent claude-code` | Plugin recognition |
| OpenCode | `npx forkwing@latest --agent opencode` | Project discovery on 1.19.6 |

[Host support](docs/compatibility.md) · [Offline install and removal](docs/install.md) · [Download v1.1.0](https://github.com/redcode9/Forkwing/releases/tag/v1.1.0)

## What changes between models?

The lead can vary instruction detail using evidence from comparable tasks. Unknown or conflicting model reports fall back to generic guidance. A model name alone never earns a lighter review.

The optional Python 3.11+ helper checks plans, prepares assignments and extracts failures from test logs. [Try the CSV example locally](docs/how-it-works.md#see-the-decision-locally) without starting a model.

## How does Forkwing compare with Superpowers and Oh My OpenAgent?

**We have no measured head-to-head results yet.** The [pilot plan](docs/comparison.md) schedules 120 runs across eight tasks, three repetitions and five workflows. Native execution provides a baseline. Running Forkwing with generic and adaptive guidance helps isolate the effect of changing the instructions.

The first question is whether Forkwing solves the same tasks with fewer tokens. We count failed attempts, retries and worker usage. A separate [confirmation study](docs/comparison.md#efficiency-confirmation) requires at least 40 fresh tasks and five repetitions. Forkwing must meet both the success and token thresholds against each competitor separately. The [stronger comparison](docs/comparison.md#joint-competitive-analysis) also requires a success advantage above five percentage points, lower latency, lower cost per success and fewer conflicts against both competitors.

## What we measured locally

Across consecutive Flask and Click releases, Forkwing reconstructed 39 Python files exactly from prior content and incremental reads. One oversized Click file was excluded. On the second read, the data exchanged fell by 59.9% for Flask and 79.4% for Click. The [experiment log](docs/experiments.md) includes cold reads, exclusions and cases where experimental scheduling or routing cost more.

| Local example | Before | After | Fewer bytes |
|---|---:|---:|---:|
| Full task state → one worker assignment | 1,558 B | 860 B | 44.8% |
| Test log → failure preview | 17,072 B | 4,081 B | 76.1% |

These examples measure UTF-8 bytes. In the [eight-project lab](docs/lab.md), all eight starting versions failed their checks and all eight reference fixes passed. That verifies the tests can distinguish those versions. No agent wrote the fixes during the run.

### Reproduce the checks

From a checkout with Python 3.11, Git and Node.js 24 on PATH, run the following commands. They need no model credentials.

```sh
npm test
python3.11 -m unittest discover -s tests
python3.11 bench/compact.py
python3.11 bench/compare.py --dry-run
```

The last command prints the schedule and lists what the pilot lacks for confirmation. It makes no model calls. On macOS, you can also [exercise the full schedule with a scripted adapter](docs/comparison.md#offline-adapter-rehearsal-on-macos).

[Reproduce the results](docs/results.md) · [Native worker exercise](docs/validation.md) · [Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · Created by [redcode9](https://github.com/redcode9)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=flat&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redcode9)

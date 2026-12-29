# Workflows compared with Forkwing

This page says which tools we compare with Forkwing, how we load them and what the comparison cannot show. It has no results. The state is that of 23 December 2026.

## Inclusion rule

Written on 23 December 2026, before any of these tools was run by us. A tool is compared with Forkwing if all of these hold:

1. **Same kind.** It changes how a coding agent plans, splits, delegates or checks general software work. A tool for one language, one domain or one step (only memory, only search, only a dashboard) does not count.
2. **Maintained.** Not archived, not announced as discontinued, and a commit on the default branch in the last 90 days.
3. **Adopted.** At least 10,000 GitHub stars on the day of the check. Stars are not usage, but they are the one public number every project has. The bar is low on purpose: it is about 3% of the largest tool here, so it removes experiments without choosing winners.
4. **Runnable by licence.** Its licence lets anyone run it for this purpose.
5. **Runs here.** It works headless (`claude -p`) in Claude Code, with an Anthropic model and an existing login, loaded for one project, without changing global settings and without a new account or key.

## Verdicts

"Include" means that the tool meets the rule. "Prepared" means that it has an entry in [`bench/manifests/arms.json`](../../bench/manifests/arms.json) with a pinned commit. Stars are rounded.

| Tool | Stars | Verdict | Reason | Source |
|---|---|---|---|---|
| Claude Code alone, with its own subagents | n/a | include, prepared (`without`) | The baseline every tool must beat | [subagents](https://code.claude.com/docs/en/sub-agents) |
| [Superpowers](https://github.com/obra/superpowers) 7.1.0 | 342k | include, prepared | Plans, delegates and reviews | [README](https://github.com/obra/superpowers#readme) |
| [mattpocock/skills](https://github.com/mattpocock/skills) 1.3.2 | 355k | include, prepared | Specs, tickets, implementation and review | [plugin](https://github.com/mattpocock/skills/blob/v1.3.2/.claude-plugin/plugin.json) |
| [ECC](https://github.com/affaan-m/ECC) 2.2.3 | 327k | include, prepared | Plans, orchestration, hooks and checks | [README](https://github.com/affaan-m/ECC/blob/v2.2.3/README.md) |
| [Addy Osmani's agent-skills](https://github.com/addyosmani/agent-skills) 0.6.21 | 126k | include, prepared | Spec, plan, build, test and review | [README](https://github.com/addyosmani/agent-skills/blob/0.6.21/README.md) |
| [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) 5.29.0 | 41k | include, prepared | Splits and delegates to teams | [README](https://github.com/Yeachan-Heo/oh-my-claudecode/blob/v5.29.0/README.md) |
| [compound-engineering](https://github.com/EveryInc/compound-engineering-plugin) 3.41.0 | 27k | include, prepared | Plans, builds and reviews without questions | [lfg](https://github.com/EveryInc/compound-engineering-plugin/blob/compound-engineering-v3.41.0/docs/guides/lfg.md) |
| [spec-kit](https://github.com/github/spec-kit) | 157k | include, not prepared | A person approves the spec and the plan, or each step is started by hand | [workflow](https://github.com/github/spec-kit/blob/v1.5.1/workflows/speckit/workflow.yml) |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | 78k | include, not prepared | Needs `openspec init` in each project and a proposal before the work | [README](https://github.com/Fission-AI/OpenSpec#readme) |
| [BMAD Method](https://github.com/bmad-code-org/BMAD-METHOD) | 57k | include, not prepared | `bmad-build-auto` works without questions, one ticket per call; each project needs BMad's setup first | [plugin](https://github.com/bmad-code-org/bmad-plugins/tree/main/plugins/method) |
| [wshobson/agents](https://github.com/wshobson/agents) | 44k | include, not prepared | A catalog of 93 plugins with no default workflow; the closest one is `agent-teams` | [agent-teams](https://github.com/wshobson/agents/tree/main/plugins/agent-teams) |
| [planning-with-files](https://github.com/OthmanAdi/planning-with-files), [GSD Core](https://github.com/open-gsd/gsd-core), [SuperClaude](https://github.com/SuperClaude-Org/SuperClaude_Framework), [Task Master](https://github.com/eyaltoledano/claude-task-master) | 13k to 29k | include, not prepared | Meet the threshold; how to run them without a person was not studied yet | their READMEs |
| [gstack](https://github.com/garrytan/gstack) | 145k | cannot run here | Its setup needs Bun, builds programs and writes into `~/.claude`; its plugin is only an installer, and the project-only setup is deprecated | [plugin notes](https://github.com/garrytan/gstack/blob/v1.113.3.0/docs/claude-plugin.md) |
| [ruflo](https://github.com/ruvnet/ruflo) | 85k | cannot run here | Its scripts fall back to `npx ...@latest`, so the code of a run cannot be pinned, and it needs its MCP server, which the harness turns off | [launcher](https://github.com/ruvnet/ruflo/blob/v3.88.1/plugins/ruflo-core/scripts/mcp-launch.cjs) |
| Claude Code `/batch` | n/a | cannot run here | Waits for a person to approve its plan and leaves the work as pull requests from worktrees; our tickets have no remote and are scored in the checkout | [commands](https://code.claude.com/docs/en/commands) |
| [agent-orchestrator](https://github.com/OrchestratorInc/agent-orchestrator) | 16k | cannot run here | A desktop app with a daemon; agent and GitHub sign-in need a person, and its result is a pull request | [README](https://github.com/OrchestratorInc/agent-orchestrator#readme) |
| [Gas Town](https://github.com/gastownhall/gastown) | 19k | cannot run here | Needs its own workspace, tmux, Dolt and services; starts Claude with `--dangerously-skip-permissions` | [agents.go](https://github.com/gastownhall/gastown/blob/v1.2.1/internal/config/agents.go) |
| [vibe-kanban](https://github.com/BloopAI/vibe-kanban) | 29k | cannot run here | A board that a person fills and reviews; its company has shut down and the community maintains it | [announcement](https://www.vibekanban.com/blog/shutdown) |
| [Oh My OpenAgent](https://github.com/code-yeongyu/oh-my-openagent) | 72k | cannot run here | No Claude Code edition, see below | [installation](https://github.com/code-yeongyu/oh-my-openagent/blob/dev/docs/guide/installation.md) |
| [oh-my-codex](https://github.com/Yeachan-Heo/oh-my-codex) | 34k | cannot run here | Made for Codex, not Claude Code | [README](https://github.com/Yeachan-Heo/oh-my-codex#readme) |
| [beads](https://github.com/gastownhall/beads) | 30k | exclude | Task memory and issue tracker only (rule 1) | [README](https://github.com/gastownhall/beads#readme) |
| [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | 243k | exclude | No push since April 2026 (rule 2) | repository |
| [anthropics/skills](https://github.com/anthropics/skills) | 211k | exclude | Skills for single domains (rule 1) | repository |
| [rattle](https://github.com/anthropics/rattle) | 31k | exclude | A programming language, not a workflow (rule 1); a research preview that is not maintained | [README](https://github.com/anthropics/rattle#readme) |
| ralph, get-shit-done, claude-squad, ccpm, agent-os | 6k to 64k | exclude | Old, archived or below the threshold (rules 2 and 3) | repositories |

This list is not complete. It starts from the tools we knew and a search of GitHub by stars.

### Oh My OpenAgent

It has three editions: for OpenCode, for Codex ("Light") and its own program. None loads into Claude Code. What is missing to run one here:

- OpenCode edition: OpenCode with a login at a model provider.
- Codex edition: a runner for Codex in this harness and a separate Codex home, because its installer writes into `~/.codex`. It would use OpenAI models, so rule 5 excludes it from the Claude comparison. It could be compared with Forkwing on Codex.
- Own program: its own install and its own login.

The setup of its own program says that it sends anonymous usage data unless `DO_NOT_TRACK=1` is set.

## How each prepared tool is loaded

Every tool gets a fresh copy of a clean checkout of its pinned commit, loaded with `--plugin-dir` for that one session. The harness refuses another commit, a changed file or an extra file. Every tool gets the same request, model, limits, permissions and scoring.

| Tool | Before the request | Extra settings | The author's way to unattended work on several tickets |
|---|---|---|---|
| Forkwing (`named`) | `/forkwing ` | skill copied into the project | The request alone |
| Superpowers | nothing | none | It starts by itself through its session hook |
| mattpocock/skills | `/mattpocock-skills:implement ` | none | `implement-spec` works tickets in parallel but first needs a spec and a tracker set up by hand, so we use `implement` |
| ECC | nothing | its data folder is moved out of the home folder | None found. `/ecc:plan` and the `orch-` commands stop for approval |
| agent-skills | nothing | none | None for tickets. `/build auto` needs a written spec and one approval |
| oh-my-claudecode | `/oh-my-claudecode:team ` | agent teams on; update check pointed at a closed port | Team mode is the documented way for parallel work. The author advises against slash commands in CI |
| compound-engineering | `/compound-engineering:lfg ` | none | `lfg` is made to run without a person. Without a remote it ends at local commits |

Run it with:

```sh
python3.11 -m bench.backlog_check --clones CLONES --venvs VENVS --tasks TASKS --output PRIVATE \
  --model claude-haiku-5-5 --most 8 --arms ARMS --modes without named superpowers \
  mattpocock-skills ecc agent-skills oh-my-claudecode compound-engineering
```

`ARMS` holds one checkout per tool, in the folder named in the manifest. Third-party code stays out of this repository. `python3.11 -m bench.arm_check --arms ARMS` makes one call of at most $0.05 per tool to see that the host loads it. A ticket round must not start for a tool that fails this check.

## Limits

- **Nobody answers.** Most of these tools are made for a person who answers questions or approves a plan. The request says that nobody can. A tool that stops to ask scores what it has done by then. This measures unattended use only, not what the tool gives a person who works with it.
- **One task shape.** Ten independent tickets favour splitting and say little about planning a large feature.
- **Settings of the host.** Plugin MCP servers are turned off for everyone, because they run outside the sandbox. A tool that relies on its server works with less than its author intends.
- **Sandbox.** Shell commands cannot reach the network or write outside the project. Hooks of a plugin run outside this sandbox, with the rights of the user.
- **Home folder.** Some hooks write state into the user's home folder. A later run can read it.
- **Models.** `--model` sets the lead model. Agent definitions of some tools ask for other models, including larger ones. Compare the models and the cost in the records.
- **Commits and branches.** The tests score the checked-out files. Work left on another branch or worktree does not count; the record shows the number of such commits.
- **Our choice.** We picked how to start each tool from its documents. Its author might choose otherwise. We take corrections.

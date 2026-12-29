# Optional offline activation preflight

`bench.activation.preflight(manifest, frozen, observed)` validates declarations for the five-arm comparison. It is an optional Python function. It does not change the default manifest, run a host, activate a skill, fetch tags, authenticate evidence or authorize spending. It calls `bench.compare.preflight` first, requiring its exact skill inventory, immutable observed revision pins, positive budgets and host/model declarations.

`frozen` is an object containing nonempty `host`, `model`, `effort`, a nonempty ordered `tools` list and ordered `review_steps` list, plus `editions` and `tags` maps keyed exactly by A–E. Host, model, edition names and all specified tags must match the manifest. Each observed arm supplies those common fields, its `edition`, `tag`, immutable `revision`, `tag_revision`, exact `skills` list and `evidence`. The observed edition and tag must match the frozen arm values, and the independently observed tag resolution must equal its pinned revision. D and E must share the same revision. Review steps must match the frozen list exactly. Define the actual required steps before collection. Tool and step ordering is significant.

Each arm's `evidence` map must contain exactly `host`, `model`, `tools`, `effort`, `edition`, `tag`, `revision`, `skills`, `review_steps`. Each value is an object with a nonempty `reference` and `independently_verified: true`. Tag evidence must cover both tag identity and its resolution. An independent operator must establish that each reference actually supports the stated field and that an edition name corresponds to the intended upstream product. The function checks declarations only. A fabricated reference, false verification claim, or consistently mislabeled frozen edition can pass. It cannot discover extra plugins omitted from the observed inventory or prove reviews occurred. Inspect evidence and obtain observations independently before use.

Synthetic controls are in [test_activation.py](../../tests/unit/test_activation.py). Run `python3 -m unittest tests.unit.test_activation`. Passing them does not establish activation or readiness for a live comparison.

# Which workflows start on the same host?

All five. On 22 December 2026 each one started on OpenCode 1.19.6 without internet access and offered its own skills to the model. Two complete rounds gave the same inventories and no mismatch.

| Workflow | Skills | Plugin commands | Tools | First request |
|---|---:|---:|---:|---:|
| Native | 1 | 0 | 10 | 30,827 B |
| Superpowers 7.1.0 | 16 | 0 | 10 | 40,978 B |
| Oh My OpenAgent 5.1.172 | 1 | 28 | 18 | 83,110 B |
| Forkwing generic | 2 | 0 | 10 | 31,251 B |
| Forkwing adaptive | 2 | 0 | 10 | 31,251 B |

OpenCode adds one built-in skill to the lists it reports. Bytes count compact JSON for a request that says “Reply with OK.” They are not tokens. A larger prompt can carry instructions that pay off later, so size alone says nothing about results.

The [check](../../bench/workflows.py) compares tools, skills, commands and the opening instructions with a [frozen inventory](../../bench/manifests/workflows.json). It also looks for the review step each workflow documents and hashes the installed source. An extra plugin, an edited source, a missing bootstrap or a missing review step fails. The [release check](../../bench/upstreams.py) covers moved tags and look-alike packages. Forkwing generic removes the host guides and model profiles from the same revision.

A match means the workflow was offered. It cannot show that a model used it or performed a review. Oh My OpenAgent normally connects to three remote services. They were unreachable in this test.

To repeat it, install the pinned Superpowers tag, `oh-my-opencode@5.1.172` and `@opencode-ai/plugin@1.19.6` in separate folders with install scripts disabled.

```sh
python3.11 -m bench.common_host --binary opencode --rg rg --superpowers sp --oh-my-opencode omo --host-deps deps
```

The [local pilot settings](../../bench/manifests/local-pilot.json) fix the host, model, sampling, limits and versions for every arm.

## First check with paid models

On 22 December 2026 we ran four small edits on Codex CLI 0.179.0 with its default model and on Claude Code 2.1.355 with Sonnet 5.6, once with Forkwing installed and once without. That is 16 runs. The eight Claude runs reported $0.53. Codex reported no price.

| Host | Forkwing | Passed | Loaded the skill | Mean seconds | Mean tokens |
|---|---|---:|---:|---:|---:|
| Codex | no | 3 of 4 | – | 13.1 | 48,633 |
| Codex | yes | 4 of 4 | 0 of 4 | 15.9 | 60,218 |
| Claude Code | no | 3 of 4 | – | 8.6 | 86,717 |
| Claude Code | yes | 4 of 4 | 0 of 4 | 9.6 | 93,848 |

**No run loaded Forkwing, so the difference in passes is not its effect.** Both failures came from one ambiguous prompt, “Stop retrying after three failed attempts”. The agent took it as an instruction to itself and changed nothing. Those quick failures also lower the averages without Forkwing. The prompt has since been rewritten.

One run per cell can find problems but cannot rank workflows. Personal Codex skills and instructions on the test machine were available in both conditions. Repeat it with `python3.11 -m bench.hosted_check --output out/hosted`. This uses your own login and quota.

## Larger tasks with paid models

The same day we ran two tasks that change five to seven modules each, with a written specification and ten hidden checks. Hosts and models are the same as above. “Named” means that the prompt starts with the command that calls Forkwing.

| Task | Host | Without | Installed | Named |
|---|---|---:|---:|---:|
| Refunds | Claude Code | 38.8 s, 193,913 tokens, $0.14 | 52.5 s, 185,030, $0.19 | 71.1 s, 251,336, $0.27 |
| Workspaces | Claude Code | 56.7 s, 207,246 tokens, $0.21 | 31.6 s, 110,607, $0.12 | 86.1 s, 511,511, $0.35 |
| Refunds | Codex | 41.9 s, 101,212 tokens | 40.1 s, 104,416 | 47.7 s, 141,711 |
| Workspaces | Codex | 37.0 s, 83,613 tokens | 37.8 s, 102,377 | 51.0 s, 155,800 |

**All 12 runs passed all ten checks. Forkwing improved nothing and, when named, took longer and used more tokens in every pair.** It never loaded unless named. The installed runs therefore show how much two runs differ by chance. The Claude runs reported $1.27 in total.

These tasks were clear and small enough for one session. A strong model does not need a coordinator there. We have not yet found a task where Forkwing helps a strong model. We wrote both tasks ourselves, with one run per cell. Repeat it with `python3.11 -m bench.hosted_check --suite large --output out/hosted-large`.

We repeated both tasks twice on Claude Code with Haiku 5.5, a much cheaper model. All eight runs passed all ten checks again. Without Forkwing a run took 62.3 s, 379,807 tokens and $0.017 on average. Named, it took 74.5 s, 470,222 tokens and $0.019. A cheaper model alone does not make these tasks hard enough to compare workflows.

### After making clear work skip the guides

The named runs above read up to four guides, and one started a reviewer. We rewrote `SKILL.md` so that clear work needs no guide, plan or extra agent. Before the next runs we fixed a rule: every check passes and the mean extra time and tokens stay within 15% on each host. Each value below is the mean of four runs, two per task.

| Host | Mode | Passed | Mean seconds | Mean tokens |
|---|---|---:|---:|---:|
| Claude Code | without | 4 of 4 | 47.2 | 197,177 |
| Claude Code | named | 4 of 4 | 48.1 (+2%) | 222,943 (+13%) |
| Codex | without | 4 of 4 | 40.1 | 100,049 |
| Codex | named | 4 of 4 | 38.2 (−5%) | 86,883 (−13%) |

The new text meets the rule. Single runs of the same cell differed by up to 67% in time, so four runs per cell cannot show that the cost is really this low. They do show that the large overhead is gone. Forkwing still improves nothing here: every run without it passed as well. The eight Claude runs reported $1.42.

A review then added a step for risky changes to the same text. Four more named runs, one per task and host, passed every check. Claude Code averaged 55.8 s and 204,711 tokens, Codex 39.2 s and 92,362. These runs had no matching runs without Forkwing in the same batch, so they only show that the overhead did not return.

## Hard tasks without Forkwing

We then looked for work that a single agent sometimes fails, because only such tasks can show a benefit. The three tasks are interrupted work with false progress notes, a vague complaint with several causes and an import that must survive a stop at any call. Before the runs we fixed a rule: keep a task only if some, but not all, runs without Forkwing fail.

| Task | Claude Code, Sonnet 5.6 | Codex, default model |
|---|---:|---:|
| Interrupted work | 3 of 3 | 3 of 3 |
| Vague complaint | 3 of 3 | 3 of 3 |
| Import that survives a stop | 3 of 3 | 3 of 3 |

**All 18 runs passed every hidden check in 26 to 47 seconds. None of these tasks can show that a workflow helps, so we do not use them for that.** The Claude runs reported $1.17.

The scorer first rejected correct solutions of the vague task because its sandbox hid the system time zones. We fixed that and scored the saved files again. No run was repeated or left out.

So far we have found no task where Forkwing improves the result of a strong model. All our tasks fit into one session. Larger real repositories remain untested.

## Cost of an installed workflow on clear work

On 22 December 2026 we ran six clear tasks on Claude Code 2.1.355 with Sonnet 5.6: alone, with Forkwing installed and with [Superpowers 7.1.0](https://github.com/obra/superpowers/releases/tag/v7.1.0) installed. The prompts named no workflow. Each task ran twice per setup, 36 runs in total for $3.76.

| Tasks | Setup | Finished | Mean seconds | Mean tokens | Mean price |
|---|---|---:|---:|---:|---:|
| 4 small | Claude Code alone | 8 of 8 | 8.9 | 89,230 | $0.054 |
| 4 small | with Forkwing | 8 of 8 | 9.0 | 96,104 | $0.058 |
| 4 small | with Superpowers | 7 of 8 | 13.4 | 132,550 | $0.089 |
| 2 larger | Claude Code alone | 4 of 4 | 46.2 | 163,955 | $0.166 |
| 2 larger | with Forkwing | 4 of 4 | 45.4 | 179,405 | $0.168 |
| 2 larger | with Superpowers | 1 of 4 | 36.0 | 216,006 | $0.203 |

**The four unfinished Superpowers runs were not wrong code.** Superpowers loaded its brainstorming skill, described a design and waited for approval without changing a file. Nobody could answer in these runs, so they count as unfinished. A person could have approved the design. These short runs also lower its averages for time, tokens and price.

Forkwing loaded in none of its 12 runs. Its result shows that installing it adds little to clear work. It does not show that it improves the work, because Claude Code alone finished everything as well.

We wrote the tasks ourselves and used one model and one host. Oh My OpenAgent is not part of this check.

### With a person who approves

We repeated the two larger tasks three times per setup. If an agent stopped without changing a file, it received one fixed answer: “Yes, go ahead as you propose. I have no further requirements.” Times leave out how long a person would need to answer. The 18 runs reported $4.14.

| Setup | Finished | Approvals needed | Mean seconds | Mean tokens | Mean price |
|---|---:|---:|---:|---:|---:|
| Claude Code alone | 6 of 6 | 0 | 45.8 | 168,654 | $0.162 |
| with Forkwing | 6 of 6 | 0 | 58.5 | 227,181 | $0.214 |
| with Superpowers | 6 of 6 | 3, in 2 runs | 65.7 | 392,751 | $0.314 |

**With an approval, Superpowers finished every run.** It used the most tokens and the highest price.

**Forkwing missed its own 15% limit here**, with 28% more time and 35% more tokens than Claude Code alone, although it never loaded. In the earlier runs of the same tasks the token difference was 9%. Its description adds about 100 tokens per request and its files appear when the agent lists the project. That explains only a small part. A larger check of this single question follows.

### Does an unused Forkwing cost anything?

We ran the two larger tasks ten more times per setup and judged these 20 runs alone, as fixed beforehand. All passed and Forkwing never loaded. They reported $3.70.

| Runs | Extra seconds | Extra tokens | Extra price |
|---|---:|---:|---:|
| 20 new runs | +8.9% (−8.7 to +28.2) | +6.6% (−13.1 to +27.8) | +11.9% (−4.4 to +29.8) |
| All 40 runs with this text | +12.3% (0.0 to +26.5) | +15.1% (+1.0 to +30.9) | +15.5% (+3.7 to +28.3) |

The ranges are 95% bootstrap intervals. **The new runs alone do not settle the question. All runs together suggest a small cost.** The second row includes the runs that made us ask, so it is not independent evidence. Until a better measurement exists, expect an unused Forkwing to add some tokens to larger tasks. We do not claim that it is free.

In all ten new runs with Forkwing the agent saw its files when it listed the project, once or twice per run. That list stays in the context for every later step. The installer on develop therefore adds 14 files instead of 45 and leaves the Python helpers out unless you ask for them. We have not measured whether this lowers the cost.

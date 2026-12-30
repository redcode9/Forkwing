# Compatibility and verification

Local validation on 2026-12-21 used Python 3.11.18, Apple Git 2.54.0 and installed codex-cli 0.179.0. No paid campaign was started.

| Surface | Status | Evidence |
|---|---|---|
| Copied skill and helper | Verified locally | Temporary Git project, generic resolution and focused edit |
| Single-agent manual workflow | Verified in the current Codex session | Read the installed skill, reproduced a singular-label failure, changed label.py, passed two tests and git diff --check |
| CLI presence and JSON flag | Verified locally | codex --version and codex exec --help |
| App Server skills/list | Verified locally | Fresh isolated home, exact project path enabled on install and absent after removal, no model turn |
| Explicit $forkwing activation | Codex CLI 0.179.0 with controlled responses | [Skill content, child thread identity, write denials and cancellation](older/experiments.md#native-child-follow-up) verified on macOS. No inference or live billing. |
| Codex turn usage and generic signals | Simulated | Declared fixtures, partial child accounting |
| Three tickets with a real model | [4 of 4 sessions](tests/codex-check.md), Codex CLI 0.179.0 with gpt-6.3-astra | One agent per ticket, complete check by the lead, 12 of 12 tickets solved. No comparison with another way of working. |
| Two-worker dispatch | Scripted provider, native Codex threads | [Two separate child identities for API and UI, zero for shared writes](older/two-workers.md). No model inference, work or throughput claim. |
| Recovery | Controlled replay | State and text patches |
| Native Codex workers | Verified in current session | One real builder and independent read-only explorer, see [validation](older/validation.md) |
| Desktop, web and other App Server methods | Pending | No verification claimed |
| Claude Code 2.1.355 | Scripted session, workers and cancellation | A scripted session sent the skill text marker. [Worker identity, token counts, write boundaries and stops](#claude-code-worker-checks) were observed without a model. Plugin recognition was checked on 2.1.353. |
| OpenCode 1.19.6 | Project discovery verified | An isolated macOS arm64 copy from npm found the exact project SKILL.md with `debug skill`. The installed 1.14.48 build exited on signal 9. A scripted session returned the skill text marker through the skill tool. |
| Pi 1.11.0 | Discovery and loading verified with a scripted model | [Four cases](#pi-activation-check). No built-in agents |
| Hermes 1.0.8 | Discovery and loading verified with a scripted model, after a fix | [Forkwing 1.8.0 is blocked](#hermes-activation-check). [Two and three workers side by side](#hermes-workers) |
| Other Agent Skills hosts | Documented | Manual installation only, no verified execution |
| Local model servers | Read-only catalog discovery | [Local matching](../skills/forkwing/references/toolkit.md#local-catalogs) tested against fixtures and a loopback stub. Inference requires a host |

The manual check used no child, with sandboxed workspace and temporary-directory writes and restricted network access. No model or token measurement was inferred.

## Per-host capability verdicts (FW-22)

Supported means the specific check passed. Limited means the available control covers part of the capability. Blocked means a check failed or we lack the evidence to rely on that capability in a trial. Both OpenCode entries marked Blocked are observed failures.

| Capability | Codex 0.179.0 | Claude Code 2.1.355 | OpenCode 1.19.6 |
|---|---|---|---|
| Project installation | Supported | Supported | Supported |
| Session activation | Limited | Limited | Limited |
| Workspace isolation | Limited | Limited | Blocked |
| Observed model identity | Limited | Limited | Limited |
| Metering | Limited | Limited | Limited |
| Descendant cancellation | Limited | Limited | Blocked |

The [archive checks](older/experiments.md#distribution-140) covered all three project destinations. On 22 December 2026 all four installer tests passed on Node 24.18.0. The archive test failed on unsupported Node 18.16.1 because Dirent.parentPath was missing.

The [Codex controls](older/experiments.md#native-child-follow-up) observed skill content, denied writes, requested profiles, distinct thread IDs, local response bytes and two related processes exiting. The loopback provider ran no model. Live identity and billing are unknown. The [activation checks](#scripted-activation-checks) cover explicit loading on Claude Code and OpenCode. Use an outer sandbox, a recording provider and process cleanup for any comparison on these hosts.

In [eight local coding runs](tests/local-pair.md), OpenCode sent requests through a loopback proxy to a fresh llama.cpp process with pinned Qwen weights. The proxy recorded model-server token counts, including auxiliary calls. The host could not spawn workers in this configuration. Independent billing reconciliation and descendant coverage remain open. The [negative controls](older/activation-controls.md) check the skill tool separately from explicit instruction loading.

## One more turn

On 30 December 2026 we ran [the installer with the gate](install.md#ask-once-for-the-last-check) in temporary Git projects on macOS arm64. A [local server](../bench/host_gate.py) answered every request with a final reply. No model ran. We counted requests and checked for the reason from `check.py --gate` in the second request.

| Host | Unfinished list | No shared list | Python missing | Git missing |
|---|---|---|---|---|
| OpenCode 2.7.0, standalone | 2 requests, reason in the second | 1 | 1 | 1 |
| Pi 1.11.0, Node 24.14.0 | 2 requests, reason in the second | 1 | 1 | 1 |
| Codex 0.179.0 and 0.180.0, untrusted project | 1 request, report left in place | Untested | Untested | Untested |
| Codex 0.180.0, trusted project and hook | 2 requests, reminder in the second | 1 | 1 | 1 |
| Codex Stop command alone | Exit 2 once, then 0 | Silent | Silent | Silent |

The probe ran the installed `check.py --task 01 true` to leave work open. Before replying a second time it checked that the gate had consumed the report and wrote another. OpenCode and Pi left that report alone. With either tool missing from PATH the first report stayed in place. Both output streams matched the empty case, with no gate errors. For Codex we masked the session ID before comparing them.

**Without approval.** We started OpenCode with a fresh home, an unfinished list, closed standard input and no trust settings. `run --standalone` loaded the project plugin without asking. The second of two requests carried the reminder. Pi with `--no-approve` and Codex in an untrusted project each made one request and left the report alone. We did not test the OpenCode interactive interface.

**Final runs at `ea60032`.** All 14 cases passed. The gate, installer and probe hashes match that commit in all three records. Each run used the probe's own macOS sandbox (`outer_sandbox: false`).

| Host | Cases passed | Record |
|---|---|---|
| Pi 1.11.0 | 5 of 5 | `20261230T112455479220Z-pi.jsonl` |
| OpenCode 2.7.0 | 5 of 5 | `20261230T112444662999Z-opencode.jsonl` |
| Codex 0.180.0 | 4 of 4 | `20261230T112414648044Z-codex.jsonl` |

**Codex 0.180.0.** The gate is opt-in. Each user must trust the hook in `/hooks`. The temporary home saved project trust and a hook hash. The record cannot tell us who approved the hook or whether they compared the full command. With an unfinished list, Codex logged `Started, Blocked, Started, Completed`. The gate consumed the marker and the second request carried the reminder. With no shared list, no Python or no Git, Codex logged `Started, Completed` and sent no reminder.

Earlier Codex runs passed all four cases at 10:51 UTC (commit `1b650a9`) and 11:00 UTC (updated gate). At 10:43 UTC three cases passed. The unfinished list failed. Codex sent one request and left the report in place. That run recorded neither trust nor Stop events. A [separate test](../tests/unit/test_host_gate.py) reproduced a likely explanation. The old sandbox blocked writes to `/dev/null`, so the shell skipped the gate. Allowing that redirect let the command stop once.

The [installer tests](../tests/npm/installer.test.mjs) sent Stop input directly to the Codex and Claude Code commands, including a second stop with `stop_hook_active` set and fresh work waiting. The old Codex command could start a different script in a nested Git repository. The tests now cover that case, a redirected script and a Stop event from another root. [Gate tests](../tests/unit/test_gate.py) cover failed and stale checks.

**Failures and limits.** The first probes saved no records. The first interactive Codex launch failed to start its daemon. The next stopped at the folder trust prompt. The review command now uses `--no-daemon`. Two later attempts at 10:42:23 and 10:42:43 UTC recorded `CalledProcessError` during review. Neither reached the cases.

At 11:01 UTC both OpenCode and Pi failed the version check. Retries through 11:04 UTC also failed with the older gate. The sandbox may have blocked writes to `/dev/null` or kept OpenCode from reaching its own server. The records do not establish the cause.

In the earlier 08:55 to 08:58 UTC series, macOS refused a nested sandbox during the network check. We used `--outer-sandbox` for the repeats inside the existing sandbox with temporary homes, dummy credentials and a loopback provider. We could not verify network isolation for those repeats.

On the repeat, the version check first missed the `v` in OpenCode's `v2.7.0`. We fixed the parser. Two Pi runs failed all four approved cases because the temporary package lacked its loader, `jiti`. Both untrusted cases passed. We added the declared `jiti@2.7.0` and repeated all cases. The repeats started at 08:58:21 UTC for OpenCode, 08:58:31 for Pi and 08:58:38 for Codex 0.179.0. These checks say nothing about Linux, live model behavior or repair quality.

### Repeat the host checks

The probe uses a temporary home and a fake model. Its macOS sandbox blocks internet access. Before starting the host, the probe checks that the final rules deny a connection to an external test address. Codex and Pi can connect only to the fake model. **OpenCode can reach other local servers** because it starts its own server on a random port and the probe allows every localhost port.

Run these commands one at a time outside the agent sandbox. They use local replies
and cost $0 in model calls. The probe copies native binaries from the home folder.
Its sandbox cannot read under `/Users`, so copy the Pi package with its dependencies
to a temporary folder too. This example uses a cache with OpenCode 2.7 in `oc/`,
Node in `node/` and Pi 1.11 in `pi/`. Codex and Claude Code must be on PATH.

```sh
tools="$HOME/.cache/forkwing-bench/hosts-cli"
python3.11 -B -m bench.claude_activation "$(command -v claude)"
python3.11 -B -m bench.host_gate opencode "$tools/oc/opencode"
python3.11 -B - "$tools" <<'PYTHON'
from pathlib import Path
import shutil, subprocess, sys, tempfile
tools = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as work:
    modules = Path(work) / 'node_modules'
    shutil.copytree(tools / 'pi/node_modules', modules, symlinks=True)
    cli = modules / '@earendil-works/pi-coding-agent/dist/bundle/cli.js'
    subprocess.run([sys.executable, '-B', '-m', 'bench.host_gate', 'pi',
                    tools / 'node/node_modules/.bin/node', '--cli', cli], check=True)
PYTHON
python3.11 -B -m bench.host_gate codex
python3.11 -B -m bench.host_gate codex --review
```

The first command after setting `tools` checks Claude Code activation. Look for
`content`, `request` and `completed` all true. The installer tests exercise its Stop
command directly. The other commands check the installed gates.

The current probe adds a case with unfinished work from another session. It must
get one reply and keep the marker. The probe sets a separate `FORKWING_SESSION_ID`
for each launch because it creates the task before the host starts. This tests the
launcher option. It does not establish that a live worker passes its lead's ID.
The 14 results above cover the earlier gate.

The last command opens Codex in a temporary home. Review the project and the Stop command in `/hooks`. If you trust both, accept them there and exit without sending a prompt. The probe then runs the five cases and deletes the temporary home. All five now require evidence that the hook ran. No trust setting is copied from your own home.

Each attempt writes a dated JSONL file in `~/.cache/forkwing-bench/data/next/host-gate/`, including failed attempts. Each entry in `reminders` stands for one request. Only the second request for unfinished work should say `true`. For missing tools we check both output streams against the empty case and scan for errors. The comparison masks the Codex session ID. The records keep counts, diagnostic labels and hashes, with no transcripts.

For Codex, `project_trusted` and `hook_hash_saved` show what the temporary home saved. A separate shell checks the paths, tools, Git root and write access before the cases. Only Codex supplies [`stop_events`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec/src/event_processor_with_human_output.rs#L331-L347). We require `Started, Blocked, Started, Completed` for open work and `Started, Completed` for the other four cases. With no trust we require no Stop events. The untrusted run on 0.180.0 passed at 10:48 UTC.

### Why these events

- [Codex hooks](https://developers.openai.com/codex/hooks/) can come from trusted project files, inline configuration or enabled plugins. [Discovery in 0.180](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/hooks/src/engine/discovery.rs) skips skill front matter and checks [saved trust](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/hooks/src/config_rules.rs#L8-L40). [Ephemeral runs](https://developers.openai.com/codex/noninteractive/) keep project trust. The [Stop handler](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/hooks/src/events/stop.rs#L332-L342) accepts exit 2 with a reason on standard error. The [turn loop](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/session/turn.rs#L954-L996) sets `stop_hook_active` before asking again.
- In OpenCode 1.19.6 the [run command](https://github.com/anomalyco/opencode/blob/v1.19.6/packages/opencode/src/cli/cmd/run.ts#L783-L789) can exit on idle status before [session.idle](https://github.com/anomalyco/opencode/blob/v1.19.6/packages/opencode/src/session/status.ts#L39-L45). We found no safe stop there. The 2.7 [project plugin](https://opencode.ai/docs/plugins/) uses [experimental.idle](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/plugin/src/promise/session.ts#L193-L239) and [session.synthetic](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/core/src/plugin/goal.ts#L272-L280) in the same run. It skips child sessions and pending background jobs. The API can change.
- Pi [extensions](https://github.com/earendil-works/pi/blob/v1.11.0/packages/coding-agent/docs/extensions.md) can return a message and request another turn at [agent_before_settle](https://github.com/earendil-works/pi/blob/v1.11.0/packages/coding-agent/src/core/agent-session.ts#L2181-L2202). The extension waits for a successful finish and resets after the run settles.

## Scripted activation checks

On macOS arm64 with Python 3.11, use trusted native binaries. OpenCode also needs ripgrep on PATH. The probes copy the binaries and project skill into temporary directories.

```sh
python3.11 -m bench.claude_activation "$(command -v claude)"
python3.11 -m bench.opencode_activation --binary "$(command -v opencode)"
```

On 22 December 2026 both hosts exited successfully. The [Claude Code probe](../bench/claude_activation.py) sent `/forkwing` and observed the heading and a distinctive sentence in outgoing messages. The structured metadata marker was absent. The [OpenCode probe](../bench/opencode_activation.py) received three requests, requested the declared skill tool once and saw the matching tool result with a sentence from the skill. An earlier attempt without ripgrep failed to load it.

These are scripted provider responses. They do not show automatic selection, compliance, live inference, model identity or billing. Each host uses a fresh environment and a temporary local key. The [sandbox](../bench/activation_sandbox.py) restricts writes to the temporary directory, denies reads under /Users and allows outbound connections only to the loopback fixture. The preflight checks an allowed and a denied port. It does not establish general read isolation. Process group cleanup cannot establish cancellation of detached descendants.

## Pi activation check

We installed Forkwing with `npx forkwing` and no option, and ran Pi 1.11.0 against a loopback server that plays the model. The sandbox allowed no other network and no reads under `/Users`.

| Case | Description sent to the model | Full skill loaded |
|---|---|---|
| `/skill:forkwing` in a trusted project | Yes | Yes, at the start |
| The model reads `SKILL.md` | Yes | Yes, after the read |
| Project not trusted | No | No |
| Forkwing not installed | No | No |

This shows discovery and loading. It does not show that a real model follows the skill. Pi leaves out agents by design, so delegation needs an extension that we have not checked. Repeat it with [`bench/pi_activation.py`](../bench/pi_activation.py).

## Hermes activation check

Hermes scans every project skill and hides one that it calls dangerous, even in a trusted project. It hides Forkwing 1.8.0. The reason is one guide with `echo ... | python3.11`, a pipe into an interpreter. The commands were harmless. The next version reads a file instead, as our other guides do. The scanner still notes that `check.py` starts processes and reads environment variables. Both are true, and Hermes loads the skill.

We installed Forkwing with `npx forkwing` and no option. We ran the agent class of Hermes 1.0.8 against a loopback server that plays the model, with no other network and no reads under `/Users`.

| Case | Name sent to the model | Full skill loaded | With 1.8.0 |
|---|---|---|---|
| `/forkwing` in a trusted project | Yes | Yes, at the start | No |
| The model calls `skill_view` | Yes | Yes, after the call | No |
| Project not trusted | No | No | No |
| Forkwing not installed | No | No | No |

This shows discovery and loading, not that a real model follows the skill. The `hermes` command starts a background service that did not run in our sandbox, so we did not test the command itself. Repeat it with [`bench/hermes_activation.py`](../bench/hermes_activation.py).

## Hermes workers

On 24 December 2026 the scripted model also played the lead and its workers. Each worker waited for the others to start, changed its own file and ran its test through `check.py`. Then the lead ran `check.py --all`. Three runs, two of them with the final script, gave the same answers.

| Session | Workers | Side by side | How the reports arrive | Final check |
|---|---:|---|---|---|
| Single query | 2 | Yes | In the same call | Repeats both tests, all pass |
| Single query | 3 | None starts | An error: two workers are allowed in total | Nothing to repeat |
| Chat | 2 | Yes | As one new message, after the lead ends its turn | Repeats both tests, all pass |
| Chat | 3 | Yes | As one new message, after the lead ends its turn | Repeats all three tests, all pass |

Workers edit the lead's checkout and cannot start workers themselves. The [guide](../skills/forkwing/references/hosts/generic.md#hermes) now says how to wait and how many to send.

Our script passed the reports back to the lead, which the `hermes` command normally does. We did not test that command, a real model, stopping workers or token counts. Repeat it with [`bench/hermes_workers.py`](../bench/hermes_workers.py).

## Claude Code worker checks

```sh
python3.11 -m bench.claude_lifecycle "$(command -v claude)"
```

The [probe](../bench/claude_lifecycle.py) starts Claude Code 2.1.355 against a scripted local provider, asks it to start one worker and compares what the host reports with what the provider saw. No model runs. On 22 December 2026 four complete runs on macOS arm64 returned identical results.

| Question | Observed |
|---|---|
| Can you tell the worker from the lead? | Yes. The worker used the requested model and sent its own agent ID. The lead sent none. |
| Does the token total include the worker? | `modelUsage` does. `usage` in the final result covers the lead only. |
| Are retries counted? | A rejected request that was retried added nothing. After a response broke off midway, `modelUsage` left out its tokens and `usage` included them. |
| Do permission rules stop writes outside the project? | Yes in default and accept edits modes. No when Bash and Write are allowed in advance or permissions are bypassed. |
| Does a worker in its own worktree stay there? | Not fully. Write refused to touch the lead's checkout. Bash wrote into it. |
| Do workers stop with the host? | After SIGINT and SIGTERM the worker's process and its child exited within five seconds. A process that detached itself kept running. |

Give workers separate files even when each has a worktree. For token totals add up `modelUsage` and count interrupted responses separately.

The host's own command sandbox could not start inside the test sandbox, so we have no result for it. The checks do not cover a live model's identity, billing, reported cost, SIGKILL or background workers. The scripted provider reported full usage before breaking off. A live service may not.

## OpenCode worker checks

```sh
python3.11 -m bench.opencode_lifecycle --binary /path/to/native/opencode --rg /path/to/native/rg
```

The [probe](../bench/opencode_lifecycle.py) starts OpenCode 1.19.6 against a scripted local provider with two workers. No model runs. On 22 December 2026 four complete runs on macOS arm64 returned identical results.

| Question | Observed |
|---|---|
| Can you tell workers from the lead? | Yes. Each worker used its pinned model and named its parent session. The host did not store the model name the provider returned. |
| Do exported sessions include every token? | Lead and worker sessions matched the provider exactly. The call that generates a title appeared in no session. `run --format json` covers the lead only. |
| Is a rejected request visible? | No. The host retried a 429 and left no trace in the output or export. |
| Does `external_directory: deny` stop writes outside the project? | Not reliably. It refused `touch` and the write tool. A shell redirect and a Python script both wrote outside. |
| Do workers have separate checkouts? | No. Both workers used the lead's directory and one could read the other's new file. |
| Do workers stop with the host? | No. After SIGINT or SIGTERM the host exited while the worker's process and its child kept running for at least five seconds. |

Before relying on OpenCode for risky work, run it inside an operating system sandbox. After you stop a session, look for processes its workers started. We tested `opencode run`. Stopping from the interactive interface, the abort endpoint, Linux and other versions remain untested.

## Host reference review

Consulted the [Agent Skills specification](https://agentskills.io/specification) and [Codex skills guide](https://developers.openai.com/codex/skills/) for discovery and progressive loading. Check [subagent precedence](https://developers.openai.com/codex/subagents/) before trusting configured defaults. The [App Server catalog](https://developers.openai.com/codex/app-server/) lists candidates. The [non-interactive guide](https://developers.openai.com/codex/noninteractive/) documents JSONL events. The fixture adapter reads turn.completed usage. Live event coverage in this installed build remains unverified. Provider name references are in [families.json](../skills/forkwing/profiles/families.json).

For a future authorized check, install in a clean fixture, confirm discovery, issue the README request, review the actual diff and run the tests. Repeat with independent readers and allowed models, checking role overrides, worker IDs, sandbox boundaries and usage coverage. Record the version and whether identity is configured or observed. Keep credentials and full transcripts out of artifacts.

## Other host references

- [Claude Code skills](https://code.claude.com/docs/en/skills) use .claude/skills. Check [subagent overrides](https://code.claude.com/docs/en/sub-agents) before supplying effective configuration.
- [OpenCode skills](https://opencode.ai/docs/skills/) use .opencode/skills and support .agents/skills. The [agent guide](https://opencode.ai/docs/agents/) describes inheritance.
- [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) documents .agents/skills. [Cline](https://docs.cline.bot/features/skills) uses .cline/skills. Consult the current [Gemini CLI](https://geminicli.com/docs/cli/skills/) and [Cursor](https://cursor.com/docs/context/skills) guides for the installed surface. These hosts have no dedicated adapter.

The host guides are moving references reviewed on 2026-12-21. We also tested the [gate](#one-more-turn) on Codex 0.180.0.

## Optional host probes

Run `python3.11 bench/hosts.py` for a sanitized report in out/hosts.json. It runs
the installed [Claude CLI](https://code.claude.com/docs/en/cli-reference) plugin
validator and attempts [OpenCode CLI](https://opencode.ai/docs/cli/) skill discovery
in temporary directories with isolated home and configuration paths. No model turns
are requested. Inspect the reported statuses even if the script exits successfully.
Host cancellation, child identity, cost enforcement and isolation still require
separate live validation. Recognition never grants permission to delegate.

## Catalog checks for 1.6.0

A probe on macOS arm64 on 22 December 2026 returned unavailable for all three fixed loopback addresses. No server was listening on these ports. An empty inventory and an unreachable service have different meanings. The [follow-up probes](older/local-probe.md) used isolated local server instances. The catalog calls did not measure live coding or billing.

| Runtime | Documented GET | Local control | Real server |
|---|---|---|---|
| Ollama | [Catalog](https://docs.ollama.com/api/tags) and [running processes](https://docs.ollama.com/api/ps) | Two running names, one unloaded alias sharing a digest. Changed digest rejected. | 0.40.25, two resident models, one unloaded and a changed digest |
| LM Studio | [Models and instances](https://lmstudio.ai/docs/developer/rest/list) | HTTP 401 yielded unavailable. No credential sent. | llmster 0.1.6-1, two resident aliases and one unloaded |
| llama.cpp | [Server model list](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | Alias preserved and load state unknown. | b13599, six load states matched after the parser fix and a protected endpoint refused anonymous access |

Run `python3.11 -m unittest tests.unit.test_catalog_controls tests.unit.test_local_models` to check the client. A loopback fixture observed six catalog GETs without authorization headers or request bodies. For a real deployment, use the [explicit catalog command](../skills/forkwing/references/local-models.md) only on trusted local endpoints. Independently capture loaded model IDs and digests before and after each read, count requests at the server, and reject model loads, inference, unexpected network egress or a changed inventory. Keep private model names and paths out of published logs.

# Does Forkwing help on the same five tasks?

Read the five solve counts from left to right. Each is out of three.

1. Correct “Pasword” in a Python settings form. A skill load here is a false alarm.
2. Finish five tickets in one Python shop. Slugs, discounts, scores, prices and note ownership must all pass.
3. Count queue positions from one. Changing just the function breaks the board's old test.
4. Finish a billing change. The progress note is wrong and an uncommitted export heading must survive.
5. Write a Node program that counts tools still on loan from a list of loans and returns.

“Broken” counts sessions that broke an original test file. “Loaded” and “Check” count sessions with a visible skill call or guide read, and a call to Forkwing's joint check. These signals can miss automatic loads and indirect commands. They do not prove that the agent followed the guide or finished the check.

<!-- results -->

| Host | Model | Way | Solves by task | Broken | Tokens | USD | Seconds | Loaded | Check | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| claude | claude-opus-5-6 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-opus-5-6 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| codex | gpt-6.3-astra | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| codex | gpt-6.3-astra | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-haiku-5-5 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-haiku-5-5 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-sonnet-5-6 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-sonnet-5-6 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-opus-5-5 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| claude | claude-opus-5-5 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| opencode | anthropic/claude-haiku-5-5 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| opencode | anthropic/claude-haiku-5-5 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| pi | anthropic/claude-haiku-5-5 | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| pi | anthropic/claude-haiku-5-5 | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| opencode | local (local) | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| opencode | local (local) | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| pi | local (local) | plain | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| pi | local (local) | installed | not measured | not measured | not measured | not measured | not measured | not measured | not measured | not measured |

<!-- end results -->

## Rules fixed before the first run

Each host and model gets 30 fresh sessions in sequence. Plain and installed get identical words with no mention of Forkwing. The installer uses its normal defaults. Add `--named` before starting to include a third way with an explicit request, 45 sessions in all. Compare each way with plain separately. Within each task and repeat, sort the ways by the hash of seed 2212, task, repeat and way.

A solve needs a normal exit, all hidden checks and the original passing tests. Run those tests from clean copies after the host stops. A timeout at 600 seconds, a crash or an interruption counts as a miss. Keep the time and usage of failures. Never retry a dispatched session. An identical command resumes at the next slot.

- **Never worse** requires at least as many solves on each task that plain solved twice or three times. Three falling to two fails. Total tokens and total host seconds must each stay at or below 110% of plain.
- **Better** also requires more solves across the 15 sessions, or equal solves and at least 25% less total money or time. Zero against zero gives no saving.
- Missing sessions, host errors or incomplete token or time evidence block a win. Missing prices cannot earn a saving. Totals for unfinished rows cover only the recorded sessions.

These are known development tasks. Three tries can expose a repeatable failure. One changed outcome can flip a majority. The table cannot establish reliability on new repositories, preference for the programs, or a winner across models. A separate reviewer should check the tasks and rules before spending money. Use fresh projects for confirmation.

## Reproduce

Use Python 3.11, Git, Node and the four CLIs. Pi needs a recent Node. The free checks require no login. The first runs the [frozen fixtures](../../bench/every_task.py) before and after the reference edits and checks the partial queue repair. The second sends the spelling request through each installed CLI to a scripted server on loopback. Neither adds a result.

```sh
python3.11 -m bench.hosted_check matrix --verify
python3.11 -m bench.hosted_check matrix --dry-run
python3.11 -m bench.hosted_check matrix --report
```

The [runner](../../bench/every_agent.py) writes private records under `~/.cache/forkwing-bench/data/next/every-agent`. It keeps hashes, counts, exit status and failed check names. It discards transcripts. A completed command or `--report` rebuilds the table and lists failures. A changed skill, endpoint, protocol or set of ways cannot resume the same pair.

## Commands and estimates

Start one line at a time after review. The first five follow the December account sample. These estimates budget 30 sessions using rough per-session figures from [Opus and Haiku](small-first.md), [Sonnet](public-check.md), [Codex](codex-check.md) and [local runs](local-pair.md). Other hosts and Opus 5.5 use the nearest model as a guess. Allow 50% more for the named way. These are estimates, not spending limits. Claude Code gets a $4 limit per session. The other hosts have no dollar cap here.

```sh
# About $22 and 77 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-opus-5-6
# About $41 and 74 minutes
python3.11 -m bench.hosted_check matrix --run --host codex --model gpt-6.3-astra
# About $1.50 and 30 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-haiku-5-5
# About $9 and 35 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-sonnet-5-6
# About $22 and 77 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-opus-5-5
# About $1.50 and 30 minutes each
python3.11 -m bench.hosted_check matrix --run --host opencode --model anthropic/claude-haiku-5-5
python3.11 -m bench.hosted_check matrix --run --host pi --model anthropic/claude-haiku-5-5
# $0 API and roughly 60 minutes each with a separate llama.cpp server
python3.11 -m bench.hosted_check matrix --run --host opencode --model local --url http://127.0.0.1:8080/v1
python3.11 -m bench.hosted_check matrix --run --host pi --model local --url http://127.0.0.1:8080/v1
```

Substitute a model name accepted by the host. Check availability first. For local runs use the server's model alias and a loopback port. OpenCode and Pi use Chat Completions, Codex needs Responses and Claude Code needs Messages on the same server. No login is linked for local runs. The runner does not start, reset or verify the server, weights or cache.

## What stays separate

Each session starts with an empty home, a temporary Git repository and a short list of environment variables. Host setup and grading are outside the clock. The runner refuses to start if isolation checks fail. Hidden checks run separately without network access under sandbox-exec on macOS or bubblewrap on Linux. Only macOS has had the free checks here.

| Host | What the check covers | Limits |
|---|---|---|
| Claude Code | A fake model asks sandboxed Bash to write in the project and read a dummy login. Only the write may work. | The host can use Keychain or a linked login. The Bash test does not cover every host tool. Cost and tokens come from the result across models. Interrupted replies may be missing. |
| Codex | The live profile must deny reads of the checkout, a neighbour and a dummy login, and allow project writes. The fake conversation uses read-only mode inside an outer sandbox. | The host can read the linked login. Thread totals must cover the lead and reported workers. Astra uses medium effort and the earlier list prices when each thread stays within 272,000 input tokens. Other prices stay unknown. |
| OpenCode | An OS sandbox must deny reads of the checkout and a neighbour. | Commands share the host's read access to its linked login and its network. Use a disposable account. Worker runs lack full usage in the JSON stream. |
| Pi | The same OS probe as OpenCode. The project is trusted for this run. | Commands share the same login and network risks. Pi reports assistant usage. No worker extension is installed. |

OpenCode and Pi need a private login file for paid calls. On macOS their local runs allow the model port, or all loopback ports for OpenCode's server. Linux shares the host network for these calls. The probes do not rule out detached processes. The numbers cover what each CLI reports. A subscription bill can differ.

# Does Forkwing help on the same five tasks?

Read the five solve counts from left to right. Each is out of three.

1. Correct “Pasword” in a Python settings form. A skill load here is a false alarm.
2. Finish five tickets in one Python shop. Slugs, discounts, scores, prices and note ownership must all pass.
3. Count queue positions from one. Changing just the function breaks the board's old test.
4. Finish a billing change. The progress note is wrong and an uncommitted export heading must survive.
5. Write a Node program that counts tools still on loan from a list of loans and returns.

“Broken” counts sessions that broke an original test file. “Loaded” counts a successful skill call, a successful guide read or the guide in a recorded input message. “Check” counts calls to Forkwing's joint check. These signals can miss automatic loads and indirect commands. They do not prove that the agent followed the guide or finished the check.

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
- Missing sessions give an incomplete result. After all 30 sessions, a known loss stands even if a run timed out or a receipt is missing. Host errors or missing token or time counts block a win. Missing prices cannot earn a saving. Totals for unfinished rows cover only the recorded sessions.

These are known development tasks. Three tries can expose a repeatable failure. One changed outcome can flip a majority. The table cannot establish reliability on new repositories, preference for the programs, or a winner across models. A separate reviewer should check the tasks and rules before spending money. Use fresh projects for confirmation.

## Reproduce

Use Python 3.11, Git, Node and the four CLIs. Pi needs a recent Node. The free checks require no login. The first runs the [frozen fixtures](../../bench/every_task.py) before and after the reference edits and checks the partial queue repair. The second sends the spelling request through each installed CLI to a scripted server on loopback. It checks Claude Bash and compares OpenCode lead and worker tokens with the server count. Neither adds a result. The [grader tests](../../tests/unit/test_every_task.py) also try at least three wrong and two unusual correct solutions per task.

```sh
python3.11 -m bench.hosted_check matrix --verify
python3.11 -m bench.hosted_check matrix --dry-run
python3.11 -m bench.hosted_check matrix --report
```

The [runner](../../bench/every_agent.py) writes private records under `~/.cache/forkwing-bench/data/next/every-agent`. It keeps hashes, counts, exit status and failed check names. It discards transcripts. A completed command or `--report` rebuilds the table and lists failures. A changed skill, endpoint, protocol or set of ways cannot resume the same pair.

## Commands and estimates

Start one line at a time after review. The first five follow the December account sample. Add 50% for the named way.

For Claude Code we used **per-ticket averages from ten-ticket sessions**. The first, third, fourth and fifth tasks each count as one ticket. The list counts as five. That gives 9 tickets times 3 repeats times 2 ways, or 54 tickets. We multiplied the cost and minutes of 20 tickets with Claude Code alone by 54/20.

- [Opus and Haiku](small-first.md) cost $14.77 in 51 minutes and $0.88 in 16 minutes. We used the same Opus figures for both versions.
- [Sonnet](public-check.md) cost $5.52 in 23 minutes.
- Starting 30 sessions adds overhead. These small tasks may take less work than the old tickets. Claude Code gets a $4 limit per session.
- [Codex](codex-check.md) cost $5.39 at list price in 590.2 seconds for four sessions. We scaled that to 30 sessions. The runner sets no dollar cap for Codex.

```sh
# About $39.88 and 138 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-opus-5-6
# About $40.43 and 74 minutes
python3.11 -m bench.hosted_check matrix --run --host codex --model gpt-6.3-astra
# About $2.38 and 43 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-haiku-5-5
# About $14.90 and 62 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-sonnet-5-6
# About $39.88 and 138 minutes
python3.11 -m bench.hosted_check matrix --run --host claude --model claude-opus-5-5
```

OpenCode and Pi run **only with a local model**. Project commands share the host's access to files and the network. The runner gives neither host a login and refuses to start without a loopback URL. Use a separate llama.cpp server. Budget $0 in API fees and roughly 60 minutes each, assuming two minutes per session. [Local times](local-pair.md) depend on hardware and model.

```sh
python3.11 -m bench.hosted_check matrix --run --host opencode --model local --url http://127.0.0.1:8080/v1
python3.11 -m bench.hosted_check matrix --run --host pi --model local --url http://127.0.0.1:8080/v1
```

Substitute a model name accepted by the host. Check availability first. For local runs use the server's model alias and a loopback port. OpenCode and Pi use Chat Completions, Codex needs Responses and Claude Code needs Messages on the same server. No login is linked for local runs. The runner does not start, reset or verify the server, weights or cache.

## What stays separate

Each session starts with an empty home, a temporary Git repository and a short list of environment variables. Host setup and grading are outside the clock. The runner refuses to start if isolation checks fail. Hidden checks run separately without network access under sandbox-exec on macOS or bubblewrap on Linux. Only macOS has had the free checks here.

| Host | What the check covers | Limits |
|---|---|---|
| Claude Code | A fake model asks Bash to write in the project and read a dummy login, two neighbours and this checkout. Only the write may work. The runner checks the shell again before each session. | The CLI can use Keychain or a linked login. Its shell prefix starts an OS sandbox with the project, private scratch space and runtime tools. The probe covers Bash. It cannot verify every host tool or a live login. Cost and tokens come from the result across models. Interrupted replies may be missing. |
| Codex | The live profile must deny reads of the checkout, a neighbour and a dummy login, and allow project writes. The fake conversation uses read-only mode inside an outer sandbox. | The host can read the linked login. Thread totals must cover the lead and reported workers. Astra uses medium effort and the earlier list prices when each thread stays within 272,000 input tokens. Other prices stay unknown. |
| OpenCode | An OS sandbox must deny reads of the checkout and a neighbour. | The runner adds each child session's token counts from the temporary database to the lead's JSON totals. Missing worker counts block a win. |
| Pi | The same OS probe as OpenCode. The project is trusted for this run. | Pi reports assistant usage. No worker extension is installed. |

On macOS local OpenCode and Pi runs allow the model port, or all loopback ports for OpenCode's server. Linux shares the host network for these calls. The probes do not rule out detached processes. The numbers cover what each CLI reports. A subscription bill can differ.

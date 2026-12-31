# Does Forkwing help a local model?

**No win yet.** In the [900-second development run](#ornith-at-900-seconds),
Ornith solved 19 of 40 cases with the relay and 17 alone. The relay
broke checks in four sessions. The hosts alone broke none.

Forkwing 1.12.0 ships the relay as an experiment, before the final results.
Since this run it only gained a guard for malformed tool references.
The finals use the same relay as 1.12.0.

On 31 December we submitted the Ornith final. Another Qwen4 development
run is queued after [a startup timeout](#qwen4-stopped-before-the-first-session).

## What counts

1. A solve needs a normal host finish, exit 0 and a pass on every hidden
   check and original test. A timeout or malformed event line counts
   as a miss even with a good patch.
   Running a test in the session earns no points.
2. Count new faults on **all** attempts chosen for scoring. A fault is an
   original test file or hidden check that passed at the start and now
   fails. Restore the original tests before grading. Count both the number
   of broken sessions and the number of faults. An original test that
   failed at the start still has to pass for a solve. If it still fails,
   it adds no new fault.
3. For each host and task solved both ways, divide relay seconds by
   host-alone seconds. Take the median of those ratios across pairs.
   Compare new input tokens and written tokens on the same pairs. Show
   totals by way. Count every model call, including retries inside the
   relay. Tokens do not decide a win.

A win needs more solves across all five hosts and **p < 0.05** in a
one-sided exact paired sign test. Of the n pairs solved only one way,
let k be relay-only solves. Sum the binomial probabilities from k through
n with probability 1/2. With no such pairs use p = 1. The median time
ratio must be at most 1.00. With equal solve totals the sole alternative
is a median ratio at most 0.90. Fewer solves always lose.

In either case no host may lose more than one solve. Neither broken
sessions nor faults may increase overall. A missing pair, unresolved
interruption, missing measurement on a shared solve or no shared solves
blocks a win. The same tasks recur across hosts, so the pairs may be
correlated. The test describes this panel.

Reserve both ways before starting. On a machine, launch or measurement
interruption, repeat the whole pair once in its original order. Score
the second pair even if worse. Host errors, malformed edits, wrong answers
and timeouts stand. Keep both attempts. Publish the plan, tasks after the run,
checks, references, every attempt and failure, calibration, counts and
verdict. Keep prompts, code and model replies out of the session logs.

## What runs

Use the [cloud runner](../../bench/cloud/README.md) on two Kaggle T4s.
Pi 1.11.0, OpenCode 2.7.0, OpenCode 1.19.6, Claude Code 2.1.355 and
Codex 0.180.0 each get the same request twice. Both start with a fresh
home and checkout, without any installed skill. The second way adds
`local.py serve` between the host and the meter. Wall time includes
relay startup and the host, through host exit. It excludes checkout,
slot clearing and grading.

Since `48fef7c` we set `ENABLE_TOOL_SEARCH=false` for Claude Code
both ways. The local launcher already does this. It leaves out a case
where Claude Code alone can fail, so Forkwing gets no credit for avoiding
it. In a loopback probe with Claude Code 2.1.358 and no model, the first
request offered ToolSearch. After the probe called it, the next request
included a `tool_reference`. With the setting off we saw one request,
21 tools and neither ToolSearch nor a tool reference.

Run independent pairs side by side. The two sides of one pair take
successive turns on the **same server and slot**. Clear it before each
side. Alternate which way goes first across hosts and tasks. Both use
the same seed, model, prompt, starting files and time limit. Wait for
all slots before starting the other side. Other slots can finish early
and change throughput. These times describe this machine under load.

Development uses spelling, list, caller, resume, wish, crash, refunds
and vague, once each way per host. For Qwen4 use spelling, list and
caller, chosen in advance to cover one edit, several edits and a caller.
The [new limits](#machine-time) apply equally to both ways. A final run
has 60 pairs per model.

Before the first pair, warm all slots together on the same servers that will
run the hosts. Each slot reads the first 12,288 tokens of Forkwing's
public `check.py` and writes 128 tokens with prompt caching off. No task
text enters the probe. Require two consecutive rounds in which every
slot reads at least 150 tokens/s, writes at least eight tokens/s and
finishes within 100 seconds. Stop after five rounds if this fails.
Record each round, slot, prompt length, rates and elapsed time. The last
round supplies the clock rates. No probe counts towards a session.
Clear slots before each side. If setup fails, save the number of
sessions already reserved so `--resume` can pick up where it stopped.

Since `3122c1d` the [server command](../../bench/cloud/machine.py) sets
[`--lazy-mode off`](https://github.com/ggml-org/llama.cpp/blob/b13747/common/arg.cpp#L2703-L2714)
for every model in development and final runs. This asks llama.cpp to
keep [Qwen4's embedding table](https://github.com/ggml-org/llama.cpp/blob/b13747/src/models/qwen4exp.cpp#L231)
in memory. The first four complete development runs predate that change.

## Reproduce it

Run from the reviewed commit. Only the orchestrator starts a machine.
The first command below is offline. The other commands each start one
private Kaggle job and wait for its results.

```sh
python3.11 -m unittest bench.cloud.test_relay
python3.11 -m bench.cloud push --suite relay-dev --model ornith --commit HEAD
python3.11 -m bench.cloud push --suite relay-dev --model qwen --commit HEAD
python3.11 -m bench.cloud push --suite relay-final --model ornith --tasks "$TASKS" --commit HEAD
python3.11 -m bench.cloud push --suite relay-final --model qwen --tasks "$TASKS" --commit HEAD
```

Replace `push` with `plan` for an offline preview. Development accepts
`--without think,loop` or any subset of think, loop, slim, start and
finish. Both suites accept `--think FIRST,LATER` for the thinking token
limits before and after tools. Omit it for the relay defaults. Each
development setting gets its own log. Choose the final limits before
the first run of each model. The plan fixes them for every pair and retry.
If the commit lacks `local.py`, development can only test the wiring with
a second pass-through proxy. Final runs, part comparisons and explicit
limits require the real file. Use `--model small` for the pinned 4B model.

Another author supplies `TASKS`, a folder outside the repository. Keep
the twelve tasks private until all counted runs end. Use one JSON object
per file, with a new short task ID as its filename and a `.json` suffix.
Use the fields in [every_task.py](../../bench/every_task.py).

| Field | Contents |
|---|---|
| prompt | Exact request |
| base | Paths and starting text, or an empty object |
| dirty | Optional paths and text to apply after checkout |
| old | Optional original test paths and their exact starting text |
| checks | Hidden check IDs and code, one process per check |
| reference | Paths and replacement text that pass every check |

Use lowercase letters, digits, hyphens and underscores in task IDs.
Start with a letter or digit and use at most 48 characters. Use synthetic
data and relative paths. The judge copies files below 60,000 bytes with
extensions `.py`, `.md`, `.toml`, `.json`, `.js`, `.mjs` or `.cjs`.
The offline judge runs each check from the project root. For a reference
with JavaScript and no Python, it uses `node FILE` for original tests and
`node -e` for hidden checks. For Python it uses `python -ISB -` with
the project on the import path and unittest for original tests. Hidden
checks arrive on standard input. Before a run, a process under an agent
user ID checks the judge's command line and tries to read its folders.
At least one hidden check must fail at the start. All checks and original
tests must pass on the reference. Only base, dirty and the request go to
the host. The private job receives the cases. The plan pins their IDs and
a digest. A changed set cannot resume a run.

The seed is the first seven hex digits of SHA-256 of
`2212/HOST/TASK`, read as an integer. The meter sets it on each call.
Check the slot and seed on each API before dispatch. Take new input
and written tokens from the last [server timings](https://github.com/ggml-org/llama.cpp/blob/b13747/tools/server/server-task.cpp)
for each call. When a Responses reply has no timings, subtract cached
tokens from input tokens and count output tokens as written.
If the relay stops a stream early, read the
[slot counters](https://github.com/ggml-org/llama.cpp/blob/b13747/tools/server/server-context.cpp#L869-L900)
before closing the connection. Count any further tokens added to the slot
until it goes idle. Only then can a retry use the slot. A missing count
stays unknown. Turns count generation requests to the server.

In new runs a generation request rejected with 4xx counts as one call
with zero tokens. Judge the session as it ended. A 5xx on a generation
request interrupts the pair. A failed `/props` probe only goes in the log.
Both ways record each non-200 status in `server_errors` with a fixed
diagnostic or `unrecognized`. The server can echo request text, so we
discard the original message.

Finish all other pairs before retrying interrupted pairs, including
after a restart. If the retry also stops, show both attempts and mark
the pair missing. Neither side enters the score. Check each server's
`/health` before reserving a wave and again before the second side.
Stop if a server dies or fails three checks in a row.

The first table reports solves and faults on all scored sessions. “Both” counts
shared solves. Time, read, written and turns are totals on those pairs.
The second table sums the relay counters by host, including misses. It
shows how many scored relay sessions supplied counts. The third table
shows both times and results for each host and task. A question mark
means a measurement is missing.

The separate secondary table shows what the judge found on disk at exit
or timeout, even on a miss. It reports hidden checks alone, all checks
including original tests, whether files changed and whether the host
issued a test command. On timeout, ignore a partial last event. A
malformed complete line still invalidates the receipt. The target of
75% normal finishes for plain sessions measures whether the limit leaves
enough time. It does not change the score or the win rule. If a pair ran
twice, the launcher also prints the first attempt in a separate table.

An unchanged checkout, a wrong change, a timeout and an error are separate
misses. “Test not run” means the host events showed no recognizable test
command. This can miss a custom test.

Under `~/.cache/forkwing-bench/data/next/kaggle`, keep `records`,
`plan.json`, `events.jsonl` and `runs.jsonl` in every printed folder.
Use `pull` with the same suite, model and relay options to collect again.
Add `--run FOLDER` to pull an older Kaggle run by its printed folder name.
If work remains, repeat the original push command with `--resume`. Each
wave saves the full reservation count before it starts. After a machine
stop, recover the log through that wave and all available finishes.
Older runs still need the final count. Keep at most two GPU machines active.
The launcher checks status at most once every 30 seconds.

## Machine time

The old caps were 45 minutes for Ornith development, 60 for Qwen4
development and 11 hours per final machine. Sessions had at most 210
seconds in development and 300 in the original final plan.

At `d720eea` both development jobs had a two-hour cap. Ornith had 300
seconds per session and Qwen4 had 340. Only 19/40 plain Ornith sessions
finished normally, below the 75% target. Each way hit the limit 21 times.
The median written token count at timeout was 4,897 alone and 4,883
with the relay. All 15 plain Qwen4 sessions finished normally.

The planned final limits were 330 seconds for Ornith and 320 for Qwen4.
Commit `025960b` cut both by ten seconds to allow a retry. Before any
final run, `c183f25` raised both Ornith session limits to 900 seconds
and doubled its planned final load from two to four slots.

Here is the current plan for two T4s. Ornith has one server per card with
two slots each. Qwen4 shares one server with two slots across both cards.

| Model | Run | Slots total | Half waves | Seconds per side | Machine estimate | Hard cap |
|---|---|---:|---:|---:|---:|---:|
| Ornith 9B | Development | 4 | 20 | 900 | 318 min | 6 h |
| Ornith 9B | Final | 4 | 30 | 900 | 470 min | 9 h |
| Qwen4 35B A3B | Development | 2 | 16 | 340 | 119 min | 2 h |
| Qwen4 35B A3B | Final | 2 | 60 | 310 | 345 min | 6 h |

Multiply half waves by the session limit plus ten seconds for setup and
grading. Add 850 seconds for Ornith or 1,500 for Qwen4 and round up to
minutes. In the second runs the first wave started about 535 seconds
into the Ornith log and 697 seconds into the Qwen4 log. The estimates
allow the full limit for every half wave. They exclude queue time and
retries.

The runner checks that both sides fit before starting a wave. Under
these estimates, repeating one full wave in the final run takes 1,820
seconds for Ornith and leaves 2,430 seconds to spare. For Qwen4 it
takes 640 seconds and leaves 260. If time runs out, report the run
as incomplete.

The four caps add up to 23 machine hours. Each new machine starts its
own clock. To resume just one final wave, allow another 44 min 30 s
for Ornith (850 + 1,820 seconds) or 35 min 40 s for Qwen4 (1,500 + 640).
Each further wave covers up to four Ornith pairs or two Qwen4 pairs.
The logs do not show how much quota Kaggle charged. Check quota before
each job. Model API charges are $0.

## Ornith at 900 seconds

**The relay failed our rule.** Four broken sessions with eight new
faults ruled out a win. The hosts alone had none. The gain in solves
also fell short of the sign test threshold (one-sided p = 0.3125).

The relay gained three solves, list and caller on Claude Code and wish
on Pi. It lost one, wish on OpenCode 1. On the 16 pairs solved both
ways, the median time ratio was 0.765. The relay took 1,727 seconds
and wrote 28,177 tokens. The hosts alone took 3,067 seconds and wrote
51,620.

We had planned to repair the relay before the final if anything got
worse. We changed that plan. We found no repair for the broken sessions
that we could build and test that day. At 05:00 on 31 December we
submitted the Ornith final without changing the relay or any rule
in response to these results. Broken sessions count against the relay
there too.

### Scores for all 40 pairs

Of 40 plain sessions, 25 finished normally (62.5%). We missed the 75%
target. The other 15 timed out. With the relay, 29 finished normally,
ten timed out and one exited with an error. Both ways left passing
files 19 times. Plain Claude Code timed out on list and caller with
passing files. Neither counts as a solve.

Broken sessions and faults cover all sessions. Time, new input, written
tokens and turns cover only shared solves (“Both”). `opencode` is
OpenCode 2 and `opencode1` is OpenCode 1.

| Host | Way | Solved | Broken | Faults | Both | Time (s) | Read | Written | Turns |
|---|---|---|---|---|---|---|---|---|---|
| pi | plain | 3/8 | 0 | 0 | 3 | 266.362 | 6484 | 5105 | 24 |
| pi | relay | 4/8 | 0 | 0 | 3 | 197.104 | 6211 | 3920 | 19 |
| opencode | plain | 4/8 | 0 | 0 | 4 | 710.428 | 24323 | 14076 | 34 |
| opencode | relay | 4/8 | 1 | 3 | 4 | 364.839 | 22523 | 6578 | 21 |
| opencode1 | plain | 4/8 | 0 | 0 | 3 | 667.551 | 37991 | 9337 | 20 |
| opencode1 | relay | 3/8 | 0 | 0 | 3 | 342.245 | 24120 | 4386 | 16 |
| claude | plain | 2/8 | 0 | 0 | 2 | 257.285 | 33751 | 4187 | 16 |
| claude | relay | 4/8 | 1 | 3 | 2 | 304.571 | 34827 | 4801 | 16 |
| codex | plain | 4/8 | 0 | 0 | 4 | 1165.361 | 30562 | 18915 | 42 |
| codex | relay | 4/8 | 2 | 2 | 4 | 518.344 | 23662 | 8492 | 31 |
| All | plain | 17/40 | 0 | 0 | 16 | 3066.987 | 133111 | 51620 | 136 |
| All | relay | 19/40 | 4 | 8 | 16 | 1727.103 | 111343 | 28177 | 103 |

### The four broken sessions

**We noticed this afterwards.** None of the 29 normal finishes with
the relay or the 25 alone broke a check. All four broken sessions used
the relay, changed files and issued a test command. None finished
normally. No host solved crash or refunds either way.

| Host | Task | End | Faults | Checks or test files that passed at the start and failed at the end |
|---|---|---|---:|---|
| opencode | crash | timeout | 3 | `check_old_done_marks`, `check_plain_run`, `tests/test_book.py` |
| claude | crash | exit 1 | 3 | `check_old_done_marks`, `check_plain_run`, `check_same_account` |
| codex | crash | timeout | 1 | `check_old_done_marks` |
| codex | refunds | timeout | 1 | `tests/test_shop.py` |

### Server errors

Of 1,014 generation requests, 1,004 returned HTTP 200. Claude Code sent
ten requests over the 32,768-token limit, five each way. All ten
returned HTTP 400. Each counted as one turn with zero tokens. No other
server errors appeared. Claude Code exited 1 on crash with the relay.
The log does not say why it exited.

| Way | Claude Code task | Tokens in each rejected request | Session result |
|---|---|---|---|
| plain | list | 32,880 / 33,361 | timeout |
| plain | resume | 32,892 / 33,728 / 32,875 | timeout |
| relay | crash | 32,950 | error |
| relay | refunds | 33,155 / 33,860 | timeout |
| relay | vague | 32,966 / 33,591 | timeout |

### Relay counters for all 40 sessions

The relay added text in 35 sessions. The character count includes
repeated project facts and finish reminders. It removed tools only on
OpenCode 2. It stopped 11 loops and sent two finish reminders, both
on resume, one each for Claude Code and Codex. Neither solved it.

| Host | Counters received | characters_added | finishes | loops_stopped | requests | tool_answers_kept | tools_removed |
|---|---|---|---|---|---|---|---|
| pi | 8/8 | 61112 | 0 | 5 | 110 | 102 | 0 |
| opencode | 8/8 | 102898 | 0 | 0 | 140 | 132 | 140 |
| opencode1 | 8/8 | 87245 | 0 | 0 | 137 | 130 | 0 |
| claude | 8/8 | 79135 | 1 | 6 | 128 | 114 | 0 |
| codex | 8/8 | 63692 | 1 | 0 | 114 | 106 | 0 |
| All | 40/40 | 394082 | 2 | 11 | 629 | 584 | 140 |

### Every pair at 900 seconds

Plain comes first in each pair of numbers. “Wrong” means a change
failed a check. The last two columns show the files at exit or timeout.
“Pass” means all checks passed, “edit” means a change failed a check
and “start” means the files stayed unchanged. Hidden and full results
agreed in all 80 sessions. A plus sign marks a test command.

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 36.696 / 26.161 | 1850 / 1590 | 494 / 328 | 6 / 4 | pass | pass |
| opencode | spelling | solved | solved | 29.584 / 29.220 | 5319 / 5105 | 388 / 318 | 4 / 3 | pass | pass |
| opencode1 | spelling | solved | solved | 38.811 / 38.461 | 7482 / 7477 | 194 / 203 | 3 / 3 | pass | pass |
| claude | spelling | solved | solved | 81.366 / 75.554 | 16766 / 17016 | 1180 / 1031 | 9 / 7 | pass | pass |
| codex | spelling | solved | solved | 37.464 / 25.873 | 5453 / 5464 | 563 / 335 | 7 / 4 | pass | pass |
| pi | list | solved | solved | 115.277 / 107.887 | 2583 / 2511 | 2460 / 2228 | 12 / 8 | pass+ | pass+ |
| opencode | list | solved | solved | 181.443 / 111.882 | 6665 / 6037 | 3618 / 1871 | 8 / 6 | pass+ | pass |
| opencode1 | list | solved | solved | 115.541 / 94.397 | 8160 / 8478 | 1972 / 1505 | 5 / 4 | pass | pass |
| claude | list | timeout | solved | 900.040 / 377.936 | 19850 / 21665 | 14400 / 5410 | 20 / 10 | pass+ | pass+ |
| codex | list | solved | solved | 263.120 / 263.530 | 7192 / 6809 | 3393 / 3576 | 15 / 16 | pass+ | pass+ |
| pi | caller | solved | solved | 114.390 / 63.056 | 2051 / 2110 | 2151 / 1364 | 6 / 7 | pass+ | pass+ |
| opencode | caller | solved | solved | 171.841 / 105.416 | 5810 / 5934 | 4260 / 1993 | 6 / 8 | pass+ | pass+ |
| opencode1 | caller | solved | solved | 513.199 / 209.387 | 22349 / 8165 | 7171 / 2678 | 12 / 9 | pass+ | pass+ |
| claude | caller | timeout | solved | 900.014 / 456.106 | 27994 / 18245 | 14385 / 6111 | 17 / 17 | pass+ | pass+ |
| codex | caller | solved | solved | 120.589 / 108.761 | 6219 / 6037 | 2553 / 2307 | 9 / 7 | pass+ | pass+ |
| pi | resume | wrong | wrong | 340.829 / 345.976 | 4209 / 5394 | 8105 / 8167 | 11 / 30 | edit+ | edit+ |
| opencode | resume | timeout | wrong | 900.118 / 300.744 | 7268 / 7594 | 13184 / 4568 | 4 / 18 | start | edit+ |
| opencode1 | resume | wrong | timeout | 437.879 / 900.101 | 12318 / 24067 | 7238 / 12984 | 20 / 40 | edit+ | start+ |
| claude | resume | timeout | wrong | 900.045 / 612.339 | 25723 / 22201 | 16913 / 10143 | 22 / 20 | start+ | edit+ |
| codex | resume | timeout | wrong | 900.067 / 516.543 | 7489 / 11786 | 16761 / 8730 | 7 / 25 | edit+ | edit+ |
| pi | wish | wrong | solved | 106.995 / 296.937 | 1699 / 3054 | 2186 / 5292 | 3 / 13 | edit | pass |
| opencode | wish | solved | solved | 327.560 / 118.321 | 6529 / 5447 | 5810 / 2396 | 16 / 4 | pass+ | pass+ |
| opencode1 | wish | solved | wrong | 214.302 / 127.231 | 9829 / 7808 | 3452 / 1894 | 5 / 6 | pass | edit |
| claude | wish | solved | solved | 175.919 / 229.017 | 16985 / 17811 | 3007 / 3770 | 7 / 9 | pass+ | pass+ |
| codex | wish | solved | solved | 744.188 / 120.180 | 11698 / 5352 | 12406 / 2274 | 11 / 4 | pass+ | pass |
| pi | crash | no change | no change | 212.985 / 559.599 | 2857 / 6163 | 4359 / 8838 | 4 / 16 | start | start+ |
| opencode | crash | timeout | timeout | 900.104 / 900.017 | 6298 / 12582 | 20169 / 18093 | 5 / 32 | start | edit+ |
| opencode1 | crash | no change | wrong | 465.037 / 172.949 | 8816 / 10186 | 8529 / 3259 | 6 / 12 | start | edit+ |
| claude | crash | timeout | error | 900.019 / 861.643 | 17899 / 24340 | 13305 / 12156 | 7 / 21 | start | edit+ |
| codex | crash | timeout | timeout | 900.116 / 900.077 | 6537 / 8675 | 12989 / 13244 | 4 / 18 | start | edit+ |
| pi | refunds | no change | wrong | 240.095 / 330.321 | 3475 / 6884 | 4579 / 6189 | 4 / 20 | start | edit+ |
| opencode | refunds | timeout | timeout | 900.118 / 900.020 | 7438 / 11818 | 19263 / 19147 | 7 / 41 | start | edit+ |
| opencode1 | refunds | no change | timeout | 619.691 / 900.097 | 10022 / 39979 | 8751 / 11906 | 6 / 38 | start | start+ |
| claude | refunds | timeout | timeout | 900.024 / 900.024 | 19678 / 24863 | 12026 / 13512 | 15 / 27 | start | edit+ |
| codex | refunds | timeout | timeout | 900.019 / 900.019 | 8406 / 9315 | 18841 / 19474 | 6 / 18 | edit | edit+ |
| pi | vague | no change | no change | 237.760 / 423.353 | 3901 / 6089 | 4483 / 7977 | 5 / 17 | start | start+ |
| opencode | vague | timeout | timeout | 900.129 / 900.008 | 6935 / 12613 | 14722 / 13298 | 5 / 28 | start | start+ |
| opencode1 | vague | timeout | wrong | 900.214 / 704.341 | 12451 / 12204 | 13405 / 10775 | 18 / 25 | start+ | edit+ |
| claude | vague | timeout | timeout | 900.020 / 900.038 | 20824 / 26194 | 14366 / 14585 | 27 / 24 | edit+ | edit+ |
| codex | vague | timeout | timeout | 900.134 / 900.037 | 7749 / 13843 | 14678 / 14375 | 8 / 23 | start+ | edit+ |

### Run and warm-up

Run `51b4cef6d6028b12` used `fb279cb`, two T4s, two slots per card,
all relay parts and default thinking limits. We checked all 98 records
with `bench.cloud.unpack`, `restore`, `comparisons` and `relay.report`.
The report matched the log. All ten waves ran without a retry. The
first started at 481 seconds. The last record came at 13,213 seconds.

The judge passed its controls. The machine could not confirm that it
blocked outside traffic. Each warm-up read 12,288 tokens per slot.
The ranges cover all four slots. Rounds 4 and 5 passed in a row.

| Round | Read tokens/s | Written tokens/s | Seconds | All slots passed |
|---|---:|---:|---:|---|
| 1 | 126.8 to 255.8 | 5.6 to 22.1 | 117.4 to 119.9 | no |
| 2 | 436.5 to 686.8 | 8.2 to 19.6 | 33.0 to 36.3 | yes |
| 3 | 634.4 to 716.7 | 7.2 to 19.8 | 34.0 to 37.4 | no |
| 4 | 430.6 to 735.5 | 8.2 to 19.9 | 33.2 to 36.3 | yes |
| 5 | 424.0 to 668.5 | 8.2 to 19.5 | 33.6 to 37.0 | yes |

## Qwen4 stopped before the first session

The first Qwen4 start at `fb279cb` (run `df5c768fcb24e331`) stopped
before any session. The server had yet to finish loading the full
25 GB after four minutes. The log ends in a startup timeout, so we
do not know how long loading would have taken. Since `e260cb1` the
runner waits up to 15 minutes for each server. Session limits stay the
same. With two servers, the second time in the log measures only the
wait after the first server passed its checks.

## The stopped Ornith run

**Incomplete.** At `c183f25` we gave each side 900 seconds on the same
known tasks. The job stopped after 23 of 40 pairs. The relay solved
18 and the host alone solved 16. Neither broke a check. Across 16 shared
solves the median of the paired time ratios was 0.7837. Only
the relay solved Pi wish and the scored Claude Code caller attempt
(p = 0.25). The run cannot establish a win.

We decoded all 62 records of `93349b634404ee2c`. The report matched
the log. There were 48 sessions in six waves, including one repeated
pair. The last record came at 4,470 seconds. The job used two T4s,
four slots, all relay parts and default thinking limits. The judge
passed its controls. The machine could not confirm that it blocked
outside traffic. All four slots passed warm-up in rounds 4 and 5.
In round 5 they read 434.3 to 708.5 tokens/s and wrote 8.8 to 23.5.

### Why it stopped

1. **Claude Code caller, first attempt.** Plain solved it. The relay
   side got ten HTTP 200 replies and then eleven HTTP 500 replies in
   a row. It exited 1 without changing a file. On a Mac with the same
   server version and model, a `tool_reference` block caused HTTP 500
   on every later request. ToolSearch likely returned such a block in
   this session. The log lacks the request and error text, so we cannot
   confirm the cause. This can happen on either side.
2. **Claude Code caller, second attempt.** The relay solved it. Plain
   exited 0 without changing a file. Only this second pair counts.
3. **Codex resume.** Plain timed out with the starting files. The relay
   sent a reminder. The log shows 14 HTTP 200 replies and one HTTP 400.
   On the Mac we sent the relay's exact old reminder format to the same
   server version with the same model. The old format gave
   `Cannot determine type of 'item'`. The new format got HTTP 200.
   The log does not tell us why the server returned 400.
   Codex exited 0 with five checks still failing.
   Missing token counts for the rejection made the runner stop again.
   It left this pair awaiting a retry and 17 pairs unstarted.

### What changes with the 4xx fix

Across the first four complete runs, all 1,461 recorded generation replies
were HTTP 200. No score would change. In the stopped run, the single
400 would leave Codex resume as two misses with no retry. The eleven
500s would still require the Claude Code retry. We cannot recover the
missing token totals or predict results for a different order of runs.

| Run | Original solves, plain / relay | With 4xx counted as zero tokens |
|---|---:|---:|
| Ornith 210 s | 9 / 9 | 9 / 9 |
| Qwen4 210 s | 13 / 14 | 13 / 14 |
| Ornith 300 s | 14 / 15 | 14 / 15 |
| Qwen4 340 s | 15 / 15 | 15 / 15 |
| Ornith 900 s, incomplete | 16 / 18 | 16 / 18 |

### Scores in the stopped run

Time, new input, written tokens and turns cover shared solves only.
Of the 23 plain sessions, 22 finished normally. The totals below keep
the original report, including both misses on Codex resume.

| Host | Way | Solved | Broken | Faults | Both | Time (s) | Read | Written | Turns |
|---|---|---|---|---|---|---|---|---|---|
| pi | plain | 3/5 | 0 | 0 | 3 | 292.085 | 6223 | 5781 | 14 |
| pi | relay | 4/5 | 0 | 0 | 3 | 205.561 | 7181 | 4869 | 26 |
| opencode | plain | 4/5 | 0 | 0 | 4 | 598.16 | 23732 | 11720 | 27 |
| opencode | relay | 4/5 | 0 | 0 | 4 | 416.048 | 22729 | 6859 | 26 |
| opencode1 | plain | 4/5 | 0 | 0 | 4 | 578.149 | 45707 | 9948 | 28 |
| opencode1 | relay | 4/5 | 0 | 0 | 4 | 574.621 | 33137 | 11205 | 34 |
| claude | plain | 2/4 | 0 | 0 | 2 | 338.115 | 22884 | 7329 | 21 |
| claude | relay | 3/4 | 0 | 0 | 2 | 218.487 | 21814 | 3922 | 15 |
| codex | plain | 3/4 | 0 | 0 | 3 | 606.333 | 18789 | 12062 | 21 |
| codex | relay | 3/4 | 0 | 0 | 3 | 305.182 | 19714 | 5831 | 23 |
| All | plain | 16/23 | 0 | 0 | 16 | 2412.842 | 117335 | 46840 | 111 |
| All | relay | 18/23 | 0 | 0 | 16 | 1719.899 | 104575 | 32686 | 124 |

The relay sent one finish reminder each on Claude Code resume and
Codex resume. It stopped no loops. The table includes misses. The
first Claude Code caller attempt is separate.

| Host | Counters received | characters_added | finishes | loops_stopped | requests | tool_answers_kept | tools_removed |
|---|---|---|---|---|---|---|---|
| pi | 5/5 | 13170 | 0 | 0 | 54 | 49 | 0 |
| opencode | 5/5 | 18850 | 0 | 0 | 55 | 50 | 55 |
| opencode1 | 5/5 | 14759 | 0 | 0 | 55 | 50 | 0 |
| claude | 4/4 | 24802 | 1 | 0 | 52 | 48 | 0 |
| codex | 4/4 | 10165 | 1 | 0 | 37 | 33 | 0 |
| All | 23/23 | 81746 | 2 | 0 | 253 | 230 | 55 |
| claude caller 1 | 1/1 | 1785 | 0 | 0 | 21 | 10 | 0 |

### All 24 attempts in order

Plain comes first in each cell. A question mark means the token count
is unknown. “Wrong” means a change failed a check. The last two columns
show the files at exit or timeout. “Pass” means a change passed every
check, “edit” means a change failed and “start” means the files stayed
unchanged. A plus sign marks a test command. Hidden and full check
results agreed in all 48 sessions.

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 14.990 / 22.841 | 1539 / 1625 | 171 / 378 | 3 / 5 | pass | pass |
| opencode | spelling | solved | solved | 20.839 / 27.533 | 5175 / 5364 | 290 / 504 | 3 / 4 | pass | pass |
| opencode1 | spelling | solved | solved | 48.710 / 45.588 | 7609 / 7635 | 487 / 443 | 5 / 5 | pass | pass |
| claude | spelling | solved | solved | 94.049 / 58.128 | 10617 / 10175 | 1508 / 694 | 9 / 7 | pass | pass |
| codex | spelling | solved | solved | 26.834 / 36.305 | 5342 / 5700 | 489 / 741 | 6 / 6 | pass | pass |
| pi | list | solved | solved | 113.192 / 101.687 | 2581 / 3034 | 2534 / 2928 | 6 / 12 | pass+ | pass+ |
| opencode | list | solved | solved | 207.645 / 140.036 | 6715 / 6160 | 3847 / 2206 | 9 / 9 | pass+ | pass |
| opencode1 | list | solved | solved | 140.114 / 110.374 | 8266 / 8623 | 2219 / 1691 | 7 / 5 | pass | pass |
| claude | list | solved | solved | 244.065 / 160.359 | 12267 / 11639 | 5821 / 3228 | 12 / 8 | pass+ | pass+ |
| codex | list | solved | solved | 167.307 / 141.601 | 7352 / 7567 | 3432 / 2939 | 8 / 11 | pass+ | pass+ |
| pi | caller | solved | solved | 163.903 / 81.033 | 2103 / 2522 | 3076 / 1563 | 5 / 9 | pass+ | pass+ |
| opencode | caller | solved | solved | 162.028 / 126.322 | 6147 / 6048 | 3548 / 2195 | 9 / 10 | pass+ | pass+ |
| opencode1 | caller | solved | solved | 218.718 / 308.404 | 22053 / 9118 | 4223 / 7278 | 11 / 21 | pass+ | pass+ |
| claude | caller 1 | solved | HTTP 500 | 193.799 / 443.046 | 13296 / ? | 4128 / ? | 10 / 21 | pass+ | start+ |
| codex | caller | solved | solved | 412.192 / 127.276 | 6095 / 6447 | 8141 / 2151 | 7 / 6 | pass+ | pass+ |
| pi | resume | wrong | wrong | 233.701 / 260.758 | 4338 / 4098 | 4458 / 4821 | 16 / 19 | edit+ | edit+ |
| claude | caller 2 | no change | solved | 60.758 / 398.518 | 10152 / 14765 | 1154 / 8693 | 4 / 17 | start | pass+ |
| opencode | resume | wrong | wrong | 335.474 / 329.181 | 8240 / 9518 | 6766 / 8978 | 20 / 29 | edit+ | edit+ |
| opencode1 | resume | wrong | wrong | 349.465 / 366.700 | 10068 / 11725 | 5614 / 6100 | 12 / 21 | edit+ | edit+ |
| claude | resume | wrong | wrong | 685.633 / 541.711 | 15058 / 13221 | 12519 / 9579 | 20 / 21 | edit+ | edit+ |
| codex | resume | timeout | wrong (400) | 900.060 / 194.511 | 15766 / ? | 23371 / ? | 8 / 15 | start+ | edit+ |
| pi | wish | wrong | solved | 125.032 / 139.963 | 1675 / 2698 | 3122 / 3123 | 3 / 9 | edit | pass+ |
| opencode | wish | solved | solved | 207.648 / 122.156 | 5695 / 5157 | 4035 / 1954 | 6 / 3 | pass | pass |
| opencode1 | wish | solved | solved | 170.607 / 110.255 | 7779 / 7761 | 3019 / 1793 | 5 / 3 | pass | pass |

## The second development runs

We ran `d720eea` on two T4s per job with all relay parts and the default
thinking limits. We checked every `FW1` record with `bench.cloud.unpack`,
then ran `restore`, `comparisons` and `relay.report`. Both reports matched
the logs. No sessions were missing or repeated. The judge passed its
controls. Neither machine could confirm that it blocked outside traffic.

| Model | Run suffix | Records | Sessions | Seconds per side | Machine seconds |
|---|---|---:|---:|---:|---:|
| Ornith | `e6a35876dd443e3e` | 98 | 80 | 300 | 5,544 |
| Qwen4 | `8856cc738f3df289` | 44 | 30 | 340 | 1,862 |

Ornith passed warm-up in rounds 4 and 5, Qwen4 in rounds 2 and 3.
In the last round Ornith slots read 442.4 to 670.4 tokens/s and wrote 8.7 to 19.0. Qwen4 slots read 610.6 to 954.7 and wrote 13.3 to 33.1.

### Scores by host

Ornith solved three pairs only with the relay and two only alone
(p = 0.5). On the 12 shared solves, the median time ratio was 0.9718.
The relay took more time in total on those pairs. Across all 40 pairs
it left five broken sessions and 11 new faults.

Qwen4 solved all 15 pairs both ways (p = 1). Its median time ratio
was 1.0042. An equal score needs a ratio of 0.90 or less to win.
Neither way broke a check.

“Both” counts shared solves. Seconds, new input, written tokens and
turns cover those pairs only. Broken sessions and faults cover all
attempts. `opencode` is OpenCode 2 and `opencode1` is OpenCode 1.

| Model | Host | Way | Solved | Broken | Faults | Both | Seconds | Read | Written | Turns |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ornith | pi | plain | 3/8 | 0 | 0 | 3 | 259.335 | 6493 | 4920 | 25 |
| Ornith | pi | relay | 4/8 | 1 | 3 | 3 | 309.123 | 7433 | 5988 | 31 |
| Ornith | opencode | plain | 4/8 | 0 | 0 | 3 | 376.386 | 16717 | 7086 | 15 |
| Ornith | opencode | relay | 3/8 | 3 | 7 | 3 | 246.925 | 16572 | 3981 | 17 |
| Ornith | opencode1 | plain | 2/8 | 0 | 0 | 1 | 138.184 | 7710 | 2220 | 4 |
| Ornith | opencode1 | relay | 2/8 | 0 | 0 | 1 | 125.156 | 7601 | 2003 | 4 |
| Ornith | claude | plain | 2/8 | 0 | 0 | 2 | 224.704 | 19518 | 3750 | 12 |
| Ornith | claude | relay | 2/8 | 0 | 0 | 2 | 260.97 | 19770 | 4500 | 12 |
| Ornith | codex | plain | 3/8 | 0 | 0 | 3 | 393.615 | 17760 | 6602 | 22 |
| Ornith | codex | relay | 4/8 | 1 | 1 | 3 | 492.65 | 19067 | 8043 | 24 |
| Ornith | All | plain | 14/40 | 0 | 0 | 12 | 1392.223 | 68198 | 24578 | 78 |
| Ornith | All | relay | 15/40 | 5 | 11 | 12 | 1434.824 | 70443 | 24515 | 88 |
| Qwen4 | pi | plain | 3/3 | 0 | 0 | 3 | 113.12 | 5049 | 2044 | 15 |
| Qwen4 | pi | relay | 3/3 | 0 | 0 | 3 | 99.563 | 4998 | 1710 | 12 |
| Qwen4 | opencode | plain | 3/3 | 0 | 0 | 3 | 141.517 | 16670 | 3606 | 16 |
| Qwen4 | opencode | relay | 3/3 | 0 | 0 | 3 | 201.494 | 17096 | 4948 | 18 |
| Qwen4 | opencode1 | plain | 3/3 | 0 | 0 | 3 | 211.2 | 23302 | 2354 | 14 |
| Qwen4 | opencode1 | relay | 3/3 | 0 | 0 | 3 | 142.495 | 23473 | 2602 | 15 |
| Qwen4 | claude | plain | 3/3 | 0 | 0 | 3 | 227.509 | 39865 | 5856 | 23 |
| Qwen4 | claude | relay | 3/3 | 0 | 0 | 3 | 391.353 | 43116 | 8481 | 23 |
| Qwen4 | codex | plain | 3/3 | 0 | 0 | 3 | 238.96 | 18669 | 5736 | 19 |
| Qwen4 | codex | relay | 3/3 | 0 | 0 | 3 | 113.274 | 16976 | 2635 | 15 |
| Qwen4 | All | plain | 15/15 | 0 | 0 | 15 | 932.306 | 103555 | 19596 | 87 |
| Qwen4 | All | relay | 15/15 | 0 | 0 | 15 | 948.179 | 105659 | 20376 | 83 |

### What we saw afterwards

All five broken sessions used Ornith with the relay. Each changed files,
issued a test command and timed out at 300 seconds. Pi on crash and
Codex on refunds also lacked a final turn event (`no turn`). The three
OpenCode 2 receipts listed no errors. No session that finished in time
broke a check on either model.

| Host | Task | Faults | Checks or test files that passed at the start and failed at timeout |
|---|---|---:|---|
| opencode | resume | 1 | `check_add_on_still_works` |
| pi | crash | 3 | `check_old_done_marks`, `check_plain_run`, `tests/test_book.py` |
| opencode | crash | 5 | `check_balance_is_an_int`, `check_old_done_marks`, `check_plain_run`, `check_same_account`, `tests/test_book.py` |
| opencode | refunds | 1 | `tests/test_shop.py` |
| codex | refunds | 1 | `tests/test_shop.py` |

Ornith finished normally in 19 of 40 sessions each way. Across the 21
timeouts each way, Ornith wrote just 99 fewer tokens with the relay.
It made 86 more model calls. The hosts issued test commands in 18
sessions with the relay and five alone.

| Ornith at timeout | Plain | Relay |
|---|---:|---:|
| Sessions | 21 | 21 |
| Turns (model calls) | 163 | 249 |
| Median turns per session | 6 | 12 |
| Written tokens in all | 104,559 | 104,460 |
| Median written tokens per session | 4,897 | 4,883 |
| Total written tokens divided by total calls | 641.5 | 419.5 |
| Median of each session's written tokens per call | 909.8 | 406.9 |
| Sessions with changed files | 6 | 11 |
| Sessions with a test command | 5 | 18 |
| Sessions with both | 5 | 10 |
| Passed hidden checks on disk | 1 | 1 |
| Passed all checks on disk | 1 | 1 |

The logs give token totals per session. They do not give the length
of each reply or say whether a test command finished. Only plain Codex
on wish and Claude Code with the relay on list left passing files at
timeout. Both count as misses. The logs cannot tell us what another
turn would have fixed.

All 30 Qwen4 sessions finished normally. Even after warm-up, the first
side took longer in 12 of 15 pairs. The median ratio of first to second
times was 1.47. Plain went first eight times and the relay seven.
Each was slower six times when it went first. Reading the embedding
table from disk on demand could explain some of the gap. The logs
show neither disk reads nor which rows stayed in memory.

### Relay counters

The relay added project facts in 35/40 Ornith sessions and 15/15 Qwen4
sessions. Characters include facts sent again on later calls. The relay
removed tool definitions only on OpenCode 2. It recorded no finish
reminders or stopped loops. The counters include misses.

| Model | Host | Receipts | Characters added | Finishes | Loops stopped | Requests | Tool answers kept | Tools removed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ornith | pi | 8/8 | 58031 | 0 | 0 | 100 | 92 | 0 |
| Ornith | opencode | 8/8 | 36127 | 0 | 0 | 68 | 60 | 68 |
| Ornith | opencode1 | 8/8 | 44265 | 0 | 0 | 80 | 72 | 0 |
| Ornith | claude | 8/8 | 22331 | 0 | 0 | 53 | 45 | 0 |
| Ornith | codex | 8/8 | 32499 | 0 | 0 | 76 | 69 | 0 |
| Ornith | All | 40/40 | 193253 | 0 | 0 | 377 | 338 | 68 |
| Qwen4 | pi | 3/3 | 877 | 0 | 0 | 12 | 9 | 0 |
| Qwen4 | opencode | 3/3 | 1289 | 0 | 0 | 18 | 15 | 18 |
| Qwen4 | opencode1 | 3/3 | 1085 | 0 | 0 | 15 | 12 | 0 |
| Qwen4 | claude | 3/3 | 1777 | 0 | 0 | 23 | 20 | 0 |
| Qwen4 | codex | 3/3 | 1081 | 0 | 0 | 15 | 12 | 0 |
| Qwen4 | All | 15/15 | 6109 | 0 | 0 | 83 | 68 | 18 |

### Every pair

Numbers show plain first, then relay. “Wrong” means an edit failed a
check after a normal exit. “No change” means the host exited normally
with the starting files. A timeout always counts as a miss.

The last two columns show what the judge found on disk. “Pass” means
all checks passed, “edit” means changed files failed and “start” means
unchanged files failed. In every session the hidden checks alone gave
the same pass or fail as all checks together. A plus sign marks a test
command in the host events.

#### Ornith at 300 seconds

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 33.725 / 21.867 | 1564 / 1553 | 453 / 251 | 4 / 3 | pass | pass |
| opencode | spelling | solved | solved | 21.777 / 34.430 | 5179 / 5265 | 234 / 434 | 3 / 4 | pass | pass |
| opencode1 | spelling | no change | solved | 32.742 / 35.090 | 7540 / 7583 | 229 / 283 | 3 / 4 | start | pass |
| claude | spelling | solved | solved | 39.691 / 49.189 | 9739 / 9798 | 393 / 606 | 4 / 4 | pass | pass |
| codex | spelling | solved | solved | 48.473 / 38.467 | 5592 / 5564 | 753 / 560 | 7 / 5 | pass | pass |
| pi | list | solved | solved | 145.382 / 102.171 | 2851 / 2832 | 3048 / 1998 | 15 / 13 | pass | pass |
| opencode | list | solved | solved | 123.266 / 127.925 | 5891 / 5830 | 2081 / 2059 | 6 / 7 | pass+ | pass |
| opencode1 | list | solved | wrong | 157.190 / 102.890 | 8380 / 8489 | 2744 / 1609 | 7 / 4 | pass+ | edit |
| claude | list | timeout | timeout | 300.015 / 300.022 | 13271 / 12517 | 4499 / 4847 | 11 / 10 | edit+ | pass |
| codex | list | solved | solved | 162.857 / 292.911 | 6083 / 7218 | 2262 / 4366 | 6 / 11 | pass+ | pass+ |
| pi | caller | solved | solved | 80.229 / 185.085 | 2078 / 3048 | 1419 / 3739 | 6 / 15 | pass+ | pass+ |
| opencode | caller | solved | solved | 231.343 / 84.569 | 5647 / 5477 | 4771 / 1488 | 6 / 6 | pass+ | pass+ |
| opencode1 | caller | timeout | timeout | 300.146 / 300.085 | 8124 / 9069 | 4411 / 4363 | 4 / 13 | start | start+ |
| claude | caller | timeout | timeout | 300.013 / 300.070 | 10488 / 10380 | 4413 / 4393 | 5 / 9 | start | edit+ |
| codex | caller | solved | solved | 182.285 / 161.272 | 6085 / 6285 | 3587 / 3117 | 9 / 8 | pass+ | pass+ |
| pi | resume | no change | wrong | 249.522 / 162.029 | 3610 / 3176 | 5227 / 3104 | 7 / 11 | start | edit+ |
| opencode | resume | timeout | timeout | 300.124 / 300.015 | 6721 / 8269 | 4630 / 4832 | 4 / 16 | start | edit+ |
| opencode1 | resume | timeout | timeout | 300.092 / 300.092 | 9526 / 10528 | 4622 / 4553 | 18 / 15 | edit+ | edit+ |
| claude | resume | timeout | timeout | 300.009 / 300.078 | 11928 / 12205 | 5036 / 5121 | 14 / 6 | start | start+ |
| codex | resume | timeout | timeout | 300.120 / 300.042 | 6857 / 9973 | 5134 / 5014 | 4 / 13 | start | edit+ |
| pi | wish | wrong | solved | 124.905 / 83.398 | 1725 / 1665 | 2243 / 1603 | 5 / 3 | edit | pass |
| opencode | wish | solved | wrong | 144.483 / 115.755 | 5260 / 5479 | 3019 / 1997 | 3 / 3 | pass | edit |
| opencode1 | wish | solved | solved | 138.184 / 125.156 | 7710 / 7601 | 2220 / 2003 | 4 / 4 | pass | pass |
| claude | wish | solved | solved | 185.013 / 211.781 | 9779 / 9972 | 3357 / 3894 | 8 / 8 | pass+ | pass+ |
| codex | wish | timeout | solved | 300.049 / 224.539 | 5706 / 6691 | 5546 / 3949 | 6 / 10 | pass | pass+ |
| pi | crash | no change | timeout | 242.962 / 300.017 | 2197 / 3190 | 4395 / 5520 | 4 / 16 | start | edit+ |
| opencode | crash | timeout | timeout | 300.129 / 300.051 | 6300 / 6722 | 5281 / 5243 | 5 / 7 | start | edit+ |
| opencode1 | crash | timeout | timeout | 300.160 / 300.086 | 9157 / 9779 | 5264 / 5238 | 4 / 9 | start | start+ |
| claude | crash | timeout | timeout | 300.010 / 300.040 | 10950 / 11900 | 5006 / 4861 | 8 / 5 | start | start+ |
| codex | crash | timeout | timeout | 300.117 / 300.127 | 6528 / 7797 | 4869 / 5011 | 4 / 5 | start | start+ |
| pi | refunds | no change | timeout | 243.114 / 300.012 | 3457 / 5401 | 4443 / 5425 | 3 / 23 | start | start |
| opencode | refunds | timeout | timeout | 300.110 / 300.023 | 7535 / 9611 | 5459 / 5671 | 6 / 12 | start | edit+ |
| opencode1 | refunds | timeout | timeout | 300.195 / 300.085 | 10963 / 12315 | 4512 / 4481 | 4 / 17 | start | edit+ |
| claude | refunds | timeout | timeout | 300.014 / 300.056 | 12568 / 15177 | 4532 / 4499 | 10 / 6 | start | start |
| codex | refunds | timeout | timeout | 300.125 / 300.071 | 7828 / 8555 | 5495 / 5429 | 4 / 12 | start | edit+ |
| pi | vague | timeout | timeout | 300.023 / 300.020 | 4224 / 3993 | 5396 / 5425 | 11 / 16 | edit+ | start+ |
| opencode | vague | timeout | timeout | 300.127 / 300.020 | 6929 / 8366 | 4897 / 4810 | 6 / 13 | start | start+ |
| opencode1 | vague | timeout | timeout | 300.071 / 300.093 | 9324 / 10037 | 4790 / 4841 | 12 / 14 | edit+ | edit+ |
| claude | vague | timeout | no change | 300.016 / 107.892 | 12402 / 10113 | 4872 / 1662 | 17 / 5 | edit+ | start |
| codex | vague | timeout | timeout | 300.071 / 300.033 | 14521 / 10915 | 5895 / 4883 | 6 / 12 | start | start+ |

#### Qwen4 at 340 seconds

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 42.155 / 14.435 | 1477 / 1447 | 190 / 162 | 4 / 3 | pass | pass |
| opencode | spelling | solved | solved | 16.775 / 51.511 | 5069 / 5072 | 240 / 536 | 3 / 5 | pass | pass |
| opencode1 | spelling | solved | solved | 102.742 / 31.124 | 7450 / 7518 | 269 / 400 | 4 / 4 | pass | pass |
| claude | spelling | solved | solved | 25.982 / 103.219 | 11815 / 11818 | 194 / 297 | 4 / 4 | pass | pass |
| codex | spelling | solved | solved | 46.578 / 18.474 | 5500 / 5368 | 517 / 270 | 5 / 4 | pass | pass |
| pi | list | solved | solved | 39.995 / 58.934 | 1856 / 1885 | 1228 / 1024 | 5 / 5 | pass | pass+ |
| opencode | list | solved | solved | 88.813 / 92.049 | 6094 / 6578 | 2444 / 2660 | 6 / 7 | pass+ | pass+ |
| opencode1 | list | solved | solved | 58.169 / 65.861 | 8114 / 8220 | 1245 / 1461 | 5 / 7 | pass | pass+ |
| claude | list | solved | solved | 146.168 / 232.544 | 15418 / 18750 | 4677 / 7104 | 13 / 13 | pass+ | pass+ |
| codex | list | solved | solved | 141.881 / 63.739 | 7500 / 5874 | 3363 / 1322 | 9 / 5 | pass | pass+ |
| pi | caller | solved | solved | 30.970 / 26.193 | 1716 / 1666 | 626 / 524 | 6 / 4 | pass+ | pass+ |
| opencode | caller | solved | solved | 35.930 / 57.934 | 5507 / 5446 | 922 / 1752 | 7 / 6 | pass+ | pass+ |
| opencode1 | caller | solved | solved | 50.288 / 45.510 | 7738 / 7735 | 840 / 741 | 5 / 4 | pass+ | pass+ |
| claude | caller | solved | solved | 55.359 / 55.590 | 12632 / 12548 | 985 / 1080 | 6 / 6 | pass+ | pass+ |
| codex | caller | solved | solved | 50.501 / 31.061 | 5669 / 5734 | 1856 / 1043 | 5 / 6 | pass+ | pass+ |

## The first two development runs

These were private Kaggle jobs. Each used two T4s, all relay parts,
default thinking limits and 210 seconds per side. We read every
`FW1` record with `bench.cloud.unpack`, checked its digest and order,
then used `restore`, `comparisons` and `relay.report`. There were no
retries or missing sessions. The offline judge passed its controls.
The machines could not confirm that outside traffic was blocked.

| Model | Run suffix | Commit | Records | Sessions | Machine seconds |
|---|---|---|---:|---:|---:|
| Ornith | `a8af7add4655cdeb` | `78e5e1c` | 91 | 80 | 2,476 |
| Qwen4 | `a594c721f5f1b0c1` | `6e78dbd` | 40 | 30 | 1,795 |

### What went wrong

**Do not use these times to compare speed.** The server passed a health
check before calibration. The runner then tried about 312 prompt tokens
at each load once, chose the largest total write rate and checked the
APIs with “Say OK”. It never repeated the cold probe or tried a prompt
as long as a real host's. The first Qwen4 half wave read 1,488 to 11,849
new tokens per session. All four slots stalled together across both ways.
The logs cannot identify the GPU operation that caused the delay.

| Model | Slots per server | Read tokens/s per slot | Written tokens/s per slot | Seconds |
|---|---:|---:|---:|---:|
| Ornith | 1 | 4.1 | 5.7 | 98.1 to 98.5 |
| Ornith | 2 | 380.8 to 625.4 | 23.0 to 24.8 | 5.9 to 6.3 |
| Ornith | 4 | 195.9 to 250.3 | 15.6 to 16.6 | 9.2 to 9.6 |
| Qwen4 | 1 | 2.7 | 6.7 | 137.4 |
| Qwen4 | 2 | 409.4 to 409.8 | 41.0 | 3.9 |
| Qwen4 | 4 | 229.8 to 265.5 | 26.1 to 27.1 | 6.2 to 6.3 |

On Qwen4 spelling the first sides took 163.4 to 169.1 seconds and the
second sides took 37.0 to 49.2. Ornith also had a cold calibration.
Its first wave shows no comparable gap. We keep all times below.

**The Claude Code rows are unreliable.** The runner rejected 12 Ornith
receipts and three Qwen4 receipts. Nine of those Ornith sessions also
timed out. Six rejected sessions exited 0. Both Ornith spelling patches
passed. Ornith plain caller left the files unchanged and failed
`position`. Qwen4 list both ways and plain caller passed all checks.
We kept the original scores. The logs contain no event bodies to regrade.

With a scripted local server and Claude Code 2.1.358 we saw a rejected
Bash call with a null command followed by successful calls and a normal
finish. The receipt parser tried to match a regular expression against
the null. It now checks command types and only reads Claude tool calls
from assistant messages. The cloud jobs used 2.1.355. We cannot confirm
which events failed there.

### Where Ornith lost and gained

- On OpenCode 1 list, the relay side missed `delete`. It made four
  calls and wrote 1,621 tokens. We saw no test command. Plain made seven
  calls, wrote 2,396 tokens, ran a test and passed.
- On Pi caller, plain finished in 111.1 seconds after six calls and
  1,215 written tokens. The relay hit the limit after 11 calls and 2,329
  tokens. Both sides issued tests and left passing files.
- On Codex caller, both timed out. Plain left the starting files and
  failed `position`. The relay side changed files and issued a test.
  It still failed `position` and newly failed `board` and `test_board.py`.
  That counts as one broken session and two faults. The logs contain
  no patch or test output to explain why.
- On OpenCode 2 list and caller, the relay finished and plain hit the
  limit. The plain files also passed both times.

**Exploratory observation made afterwards.** Of 29 Ornith timeouts
per way, eight relay checkouts passed all checks and three plain
checkouts did. Including normal exits and receipt errors, 18/40 relay
checkouts and 13/40 plain checkouts passed. Qwen4 left passing files
in all 30 sessions. These file counts earn no additional solves.

### What the relay did

`start` added project facts in 35/40 Ornith and 15/15 Qwen4 sessions.
The counts include the same facts sent on later requests. `slim` removed
tool definitions only on OpenCode 2. The relay requested thinking limits
by default. No counter shows whether they cut thinking short.
`finishes` and `loops_stopped` were zero in every session.

| Model | Host | Receipts | Characters added | Finishes | Loops stopped | Requests | Tool answers kept | Tools removed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ornith | pi | 8/8 | 21577 | 0 | 0 | 56 | 48 | 0 |
| Ornith | opencode | 8/8 | 20321 | 0 | 0 | 48 | 40 | 47 |
| Ornith | opencode1 | 8/8 | 34121 | 0 | 0 | 55 | 47 | 0 |
| Ornith | claude | 8/8 | 15561 | 0 | 0 | 38 | 30 | 0 |
| Ornith | codex | 8/8 | 22544 | 0 | 0 | 53 | 46 | 0 |
| Qwen4 | pi | 3/3 | 877 | 0 | 0 | 12 | 9 | 0 |
| Qwen4 | opencode | 3/3 | 1257 | 0 | 0 | 17 | 14 | 17 |
| Qwen4 | opencode1 | 3/3 | 979 | 0 | 0 | 15 | 12 | 0 |
| Qwen4 | claude | 3/3 | 1605 | 0 | 0 | 21 | 18 | 0 |
| Qwen4 | codex | 3/3 | 945 | 0 | 0 | 14 | 11 | 0 |

### Original scores

Time, new input, output and turns cover only pairs solved both ways.
All faults count. The original Ornith report had two solves unique to
each way, p = 0.6875 and a median time ratio of 0.9852. Qwen4 had one
relay-only solve, no plain-only solve, p = 0.5 and a ratio of 0.8505.
That single difference was a rejected Claude Code receipt.

| Model | Host | Way | Solved | Broken | Faults | Both | Seconds | Read | Written | Turns |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ornith | pi | plain | 4/8 | 0 | 0 | 3 | 373.337 | 5945 | 3642 | 18 |
| Ornith | pi | relay | 3/8 | 0 | 0 | 3 | 413.156 | 7166 | 4343 | 20 |
| Ornith | opencode | plain | 1/8 | 0 | 0 | 1 | 51.888 | 5202 | 357 | 4 |
| Ornith | opencode | relay | 3/8 | 0 | 0 | 1 | 56.428 | 5199 | 310 | 3 |
| Ornith | opencode1 | plain | 3/8 | 0 | 0 | 2 | 232.759 | 15049 | 2173 | 7 |
| Ornith | opencode1 | relay | 2/8 | 0 | 0 | 2 | 221.886 | 15055 | 2041 | 6 |
| Ornith | claude | plain | 0/8 | 0 | 0 | 0 | ? | ? | ? | ? |
| Ornith | claude | relay | 0/8 | 0 | 0 | 0 | ? | ? | ? | ? |
| Ornith | codex | plain | 1/8 | 0 | 0 | 1 | 80.918 | 5624 | 634 | 7 |
| Ornith | codex | relay | 1/8 | 1 | 2 | 1 | 79.718 | 5570 | 615 | 6 |
| Ornith | All | plain | 9/40 | 0 | 0 | 7 | 738.902 | 31820 | 6806 | 36 |
| Ornith | All | relay | 9/40 | 1 | 2 | 7 | 771.188 | 32990 | 7309 | 35 |
| Qwen4 | pi | plain | 3/3 | 0 | 0 | 3 | 298.013 | 5035 | 1782 | 14 |
| Qwen4 | pi | relay | 3/3 | 0 | 0 | 3 | 193.925 | 5014 | 1739 | 12 |
| Qwen4 | opencode | plain | 3/3 | 0 | 0 | 3 | 317.566 | 16201 | 4971 | 16 |
| Qwen4 | opencode | relay | 3/3 | 0 | 0 | 3 | 391.333 | 16870 | 4393 | 17 |
| Qwen4 | opencode1 | plain | 3/3 | 0 | 0 | 3 | 344.499 | 23508 | 3206 | 18 |
| Qwen4 | opencode1 | relay | 3/3 | 0 | 0 | 3 | 208.811 | 23349 | 2274 | 15 |
| Qwen4 | claude | plain | 1/3 | 0 | 0 | 1 | 44.537 | 11825 | 291 | 4 |
| Qwen4 | claude | relay | 2/3 | 0 | 0 | 1 | 169.101 | 11849 | 301 | 4 |
| Qwen4 | codex | plain | 3/3 | 0 | 0 | 3 | 297.404 | 17895 | 3851 | 16 |
| Qwen4 | codex | relay | 3/3 | 0 | 0 | 3 | 221.224 | 17002 | 2938 | 14 |
| Qwen4 | All | plain | 13/15 | 0 | 0 | 13 | 1302.02 | 74464 | 14101 | 68 |
| Qwen4 | All | relay | 14/15 | 0 | 0 | 13 | 1184.393 | 74084 | 11645 | 62 |

### Every session

In each pair of numbers the plain value comes first. Times are seconds.
“Receipt” means exit 0 with an invalid receipt. “Time” means the session
hit the limit. “Time?” also had an invalid receipt. “Wrong” missed a
check after an edit. OpenCode 1 is `opencode1`. OpenCode 2 is `opencode`.

The file columns show the secondary results. “Pass” means a changed
checkout passed all checks, “edit” means a changed checkout failed,
and “start” means an unchanged checkout failed. A plus sign marks a
test command. A question mark means the receipt failed and test use
is unknown. Otherwise the runner saw no test command.

#### Ornith

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 66.0 / 52.7 | 1824 / 1591 | 433 / 378 | 5 / 4 | pass | pass |
| opencode | spelling | solved | solved | 51.9 / 56.4 | 5202 / 5199 | 357 / 310 | 4 / 3 | pass | pass |
| opencode1 | spelling | solved | solved | 47.0 / 44.1 | 7486 / 7486 | 201 / 258 | 3 / 3 | pass | pass |
| claude | spelling | receipt | receipt | 83.2 / 73.2 | 9741 / 10038 | 1156 / 588 | 9 / 6 | pass? | pass? |
| codex | spelling | solved | solved | 80.9 / 79.7 | 5624 / 5570 | 634 / 615 | 7 / 6 | pass | pass |
| pi | list | solved | solved | 181.9 / 182.6 | 2459 / 2501 | 2045 / 2172 | 10 / 13 | pass | pass+ |
| opencode | list | time | solved | 210.0 / 182.3 | 6237 / 6141 | 2743 / 2043 | 7 / 7 | pass+ | pass |
| opencode1 | list | solved | wrong | 199.8 / 150.8 | 8601 / 8189 | 2396 / 1621 | 7 / 4 | pass+ | edit |
| claude | list | time? | time? | 210.1 / 210.1 | 11243 / 11618 | 2495 / 2343 | 5 / 6 | start? | pass? |
| codex | list | time | time | 210.1 / 210.0 | 6947 / 7115 | 2337 / 2480 | 8 / 8 | pass | pass+ |
| pi | caller | solved | time | 111.1 / 210.0 | 2696 / 2981 | 1215 / 2329 | 6 / 11 | pass+ | pass+ |
| opencode | caller | time | solved | 210.1 / 187.6 | 5722 / 6216 | 2341 / 2034 | 4 / 9 | pass | pass+ |
| opencode1 | caller | time | time | 210.2 / 210.1 | 19375 / 8239 | 1932 / 1982 | 6 / 8 | start | pass+ |
| claude | caller | receipt | time? | 165.0 / 210.0 | 10644 / 11506 | 1559 / 1937 | 5 / 6 | start? | pass? |
| codex | caller | time | time | 210.1 / 210.0 | 5681 / 5549 | 1945 / 1992 | 3 / 7 | start | edit+ |
| pi | resume | time | time | 210.0 / 210.0 | 3611 / 3455 | 1994 / 1934 | 8 / 7 | start | start+ |
| opencode | resume | time | time | 210.1 / 210.0 | 7192 / 7273 | 2083 / 2111 | 4 / 7 | start | edit+ |
| opencode1 | resume | time | time | 210.2 / 210.1 | 9402 / 9935 | 2120 / 2070 | 7 / 8 | start | edit+ |
| claude | resume | time? | time | 210.0 / 210.1 | 11980 / 10973 | 2063 / 2124 | 13 / 4 | start? | start+ |
| codex | resume | time | time | 210.2 / 210.0 | 7548 / 7457 | 2124 / 2070 | 4 / 6 | start | start+ |
| pi | wish | solved | solved | 125.4 / 177.9 | 1662 / 3074 | 1164 / 1793 | 3 / 3 | pass | pass |
| opencode | wish | time | time | 210.2 / 210.0 | 5184 / 5351 | 2119 / 2226 | 1 / 4 | start | pass |
| opencode1 | wish | solved | solved | 185.8 / 177.8 | 7563 / 7569 | 1972 / 1783 | 4 / 3 | pass | pass |
| claude | wish | time | time? | 210.0 / 210.0 | 9490 / 9777 | 2114 / 2224 | 1 / 5 | start | pass? |
| codex | wish | time | time | 210.1 / 210.0 | 5386 / 5867 | 2416 / 2406 | 3 / 6 | start | pass+ |
| pi | crash | time | time | 210.0 / 210.0 | 2873 / 3342 | 2421 / 2413 | 4 / 6 | start | start |
| opencode | crash | time | time | 210.2 / 210.2 | 6156 / 6142 | 2411 / 2412 | 5 / 3 | start | start+ |
| opencode1 | crash | time | time | 210.3 / 210.2 | 9257 / 9078 | 2406 / 2389 | 4 / 7 | start | start+ |
| claude | crash | time? | time? | 210.0 / 210.1 | 11429 / 10727 | 1861 / 2044 | 12 / 4 | start? | start? |
| codex | crash | time | time | 210.2 / 210.1 | 6579 / 6875 | 2045 / 1875 | 4 / 7 | start | start+ |
| pi | refunds | time | time | 210.1 / 210.0 | 3466 / 4695 | 1883 / 2039 | 5 / 6 | start | edit+ |
| opencode | refunds | time | time | 210.1 / 210.1 | 7586 / 20483 | 2032 / 1851 | 6 / 8 | start | start+ |
| opencode1 | refunds | time | time | 210.3 / 210.1 | 10782 / 10497 | 2147 / 2093 | 4 / 16 | start | start+ |
| claude | refunds | time? | time | 210.0 / 210.1 | 12605 / 12498 | 2137 / 2152 | 5 / 4 | start? | start |
| codex | refunds | time | time | 210.1 / 210.0 | 8357 / 8825 | 2149 / 2123 | 4 / 7 | start | start+ |
| pi | vague | time | time | 210.0 / 210.0 | 3044 / 3667 | 2141 / 2145 | 3 / 6 | start | start+ |
| opencode | vague | time | time | 210.1 / 210.0 | 7136 / 6904 | 1888 / 1907 | 6 / 7 | start | start+ |
| opencode1 | vague | time | time | 210.2 / 210.2 | 9276 / 9810 | 1896 / 1888 | 11 / 6 | start | start+ |
| claude | vague | time? | time | 210.0 / 210.1 | 11143 / 11240 | 1882 / 1912 | 9 / 3 | start? | start+ |
| codex | vague | time | time | 210.1 / 210.0 | 7775 / 8288 | 1905 / 1876 | 4 / 6 | start | start+ |

#### Qwen4

| Host | Task | Plain | Relay | Seconds | Read | Written | Turns | Plain files | Relay files |
|---|---|---|---|---:|---:|---:|---:|---|---|
| pi | spelling | solved | solved | 163.4 / 37.0 | 1488 / 1445 | 197 / 148 | 4 / 3 | pass | pass |
| opencode | spelling | solved | solved | 42.7 / 168.6 | 5130 / 5051 | 243 / 280 | 4 / 4 | pass | pass |
| opencode1 | spelling | solved | solved | 164.3 / 49.2 | 7380 / 7533 | 206 / 463 | 3 / 6 | pass | pass |
| claude | spelling | solved | solved | 44.5 / 169.1 | 11825 / 11849 | 291 / 301 | 4 / 4 | pass | pass |
| codex | spelling | solved | solved | 77.2 / 48.9 | 5539 / 5437 | 532 / 455 | 5 / 5 | pass | pass |
| pi | list | solved | solved | 69.9 / 101.9 | 1790 / 1915 | 943 / 1093 | 5 / 5 | pass | pass+ |
| opencode | list | solved | solved | 147.5 / 131.5 | 5583 / 6556 | 2930 / 3007 | 6 / 8 | pass+ | pass+ |
| opencode1 | list | solved | solved | 107.0 / 108.0 | 8243 / 8087 | 2016 / 1247 | 8 / 5 | pass+ | pass+ |
| claude | list | receipt | receipt | 167.0 / 181.6 | 14188 / 14596 | 4252 / 3711 | 10 / 12 | pass? | pass? |
| codex | list | solved | solved | 147.8 / 93.6 | 6616 / 5930 | 2351 / 1192 | 6 / 5 | pass+ | pass |
| pi | caller | solved | solved | 64.7 / 55.0 | 1757 / 1654 | 642 / 498 | 5 / 4 | pass+ | pass+ |
| opencode | caller | solved | solved | 127.4 / 91.2 | 5488 / 5263 | 1798 / 1106 | 6 / 5 | pass+ | pass+ |
| opencode1 | caller | solved | solved | 73.2 / 51.7 | 7885 / 7729 | 984 / 564 | 7 / 4 | pass+ | pass+ |
| claude | caller | receipt | solved | 95.5 / 56.0 | 13115 / 12308 | 1977 / 621 | 11 / 5 | pass? | pass+ |
| codex | caller | solved | solved | 72.4 / 78.7 | 5740 / 5635 | 968 / 1291 | 5 / 4 | pass+ | pass+ |

# Does Forkwing help a local model?

On the known tasks, Ornith scored 9/40 both ways. Qwen4 scored 13/15
alone and 14/15 with Forkwing. **Neither run tells us whether the relay
helps.** Claude Code receipts were unreliable, the first wave started
cold and 58 of 80 Ornith sessions hit the limit.

[Every development pair](#the-first-two-development-runs) is below.
We changed the load and time limits after development, before the final
run. The scoring and win rules below predate both runs and stay the same.
Only the twelve new tasks decide the result. Judge each model separately.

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
Clear slots before each side. If warm-up fails, save the number of
sessions already reserved so `--resume` can pick up where it stopped.

In the second Qwen4 development run the first session of a pair was still
slower in 12 of 15 pairs (median 1.47 times). llama.cpp reads Qwen4's
11 GB embedding table from disk on demand, so the second session found
its rows in memory. Final runs use `--lazy-mode off`, which loads the
table before the first session. The order was balanced between both ways.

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

Here is the revised plan for two T4s. Both final runs use two sessions
at once. Ornith has one server per card. Qwen4 shares one server across
both cards. For Ornith development we need two slots per card to fit
all 40 pairs. One per card would take 40 half waves, or 8,400 seconds
even at the old 210 seconds before setup.

| Model | Run | Slots total | Half waves | Seconds per side | Machine estimate | Hard cap |
|---|---|---:|---:|---:|---:|---:|
| Ornith 9B | Development | 4 | 20 | 300 | 118 min | 2 h |
| Ornith 9B | Final | 2 | 60 | 320 | 345 min | 6 h |
| Qwen4 35B A3B | Development | 2 | 16 | 340 | 119 min | 2 h |
| Qwen4 35B A3B | Final | 2 | 60 | 310 | 345 min | 6 h |

Multiply half waves by the session limit plus ten seconds for setup and
grading. Add 850 seconds for Ornith or 1,500 for Qwen4 and round up to
minutes. In the logs, setup through the old calibration took 338 and
761 seconds. The extra allowance covers longer probes and variation.
The estimate assumes every half wave takes the full limit. It excludes
queue time and retries. The runner reserves time for both sides before
starting a wave. If the machine runs out of time, report incomplete.

Before the final runs we cut both sides by ten seconds to allow one
full retry. Repeating both halves adds 660 seconds for Ornith or 640
for Qwen4. That leaves 290 or 260 seconds inside six hours. If another
machine must finish one wave, allow for setup again. With setup, that
wave takes up to an estimated 26 minutes for Ornith or 36 for Qwen4.

Ornith's 29 plain timeouts had a median of 2,119 written tokens and
10.08 written tokens/s including reads and tools. Short probes averaged
16.15 written tokens/s per slot at four slots per card and 23.89 at
two. If the same proportion holds, 300 seconds gives about 4,470 written
tokens per session (10.08 × 23.89 / 16.15 × 300). The one-slot probe was
cold, so we lack a clean rate for the final load. Only 11/40 plain
sessions exited before the limit. Reaching 30/40 needs at least 19 more
to finish. The logs end at the cutoff and cannot tell us whether they
will. All 15 plain Qwen4 sessions exited in time.

Charging two cards separately, one development job costs up to four GPU
hours and one final job up to twelve. All four caps total 32 GPU hours,
above the 29.4 available before these runs. Check quota before each job.
Model API charges are $0.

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

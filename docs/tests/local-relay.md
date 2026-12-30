# Does Forkwing help a local model?

These rules precede the first run. There are no results yet.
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
Allow 45 minutes for Ornith and 60 for Qwen4, including setup. From the
remaining seconds reserve 60 for shutdown, divide the rest by the number
of half waves, round down and subtract 10 per session for grading and
setup. Cap each session at 210 seconds. Final runs allow 300 seconds per
session, with 60 pairs per model. Keep the cloud calibration floor of
eight written tokens per second on every slot.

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
shows how many scored relay sessions supplied counts. The last table
shows both times and results for each host and task. A question mark
means a measurement is missing.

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

Planning estimates only. The earlier Ornith spelling smoke used four
slots per card. Qwen4 must fit across both cards. Its speed and capacity
are unverified. Assume five minutes of setup for Ornith and ten for
Qwen4. Allow the full session limit and ten seconds of overhead per side
of a wave. Exclude queue time, interruptions and retries.

| Model | Slots across both cards | Development | Final |
|---|---:|---:|---:|
| Ornith 9B | 8 | 42 min, capped at 45 | 1 h 28 min |
| Qwen4 35B A3B | 4 | 40 min, capped at 60 | 2 h 45 min |
| Qwen4 35B A3B | 2 | up to 60 min | 5 h 20 min |
| Qwen4 35B A3B | 1 | up to 60 min | 10 h 30 min |

One wave covers as many pairs as slots. At two Qwen4 slots, budget
8 h 33 min of machine time for both models including the development
caps. Charging both cards separately gives 17.1 GPU hours against
29.4 left at planning time. With one Qwen4 slot that rises to about
27.5 GPU hours. Check the remaining quota before each job. Model APIs
cost $0.

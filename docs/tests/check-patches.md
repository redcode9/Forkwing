# Which broken changes did the check catch?

The old checker caught 20 of 30 broken changes. The new one caught 27.
All seven extra catches were in Go. Both let all 30 clean changes through.

**The release check is still open.** The ten [older Ansible patches](broken-results.md)
are gone. We could not replay them. We have [seven other broken changes and
seven clean ones](#replay-of-saved-work) ready to run.

## Rules written before the first run

Each language gets ten broken changes and ten clean ones. A catch needs exit 1
and a NEW FAIL line. UNKNOWN earns no credit. Any nonzero exit on a clean
change counts as a false alarm.

Require at least 27 catches, at least nine per language, at most one false
alarm in total and no loss on these cases or the ten older results.
The median extra time must be at most ten seconds overall and per language.
A language that fails the rule must say "not checked".

## Results

| Language | Old catches | New catches | Old alarms | New alarms | Median extra seconds |
|---|---:|---:|---:|---:|---:|
| Python | 9/10 | 9/10 | 0/10 | 0/10 | -0.037 |
| JavaScript | 9/10 | 9/10 | 0/10 | 0/10 | -0.024 |
| Go | 2/10 | 9/10 | 0/10 | 0/10 | +0.643 |
| All | 20/30 | 27/30 | 0/30 | 0/30 | -0.018 |

We timed each call to the checker, including its tests and any comparison
with the old code. We subtracted the old time from the new time for each
change before taking the median. We ran the old checker first. A warm cache
and other work on the same computer can affect small differences.

After review we ran all 60 changes again with the repaired checker. Against
the same old runs, all counts stayed the same. Median extra seconds were
-0.0015 for Python, -0.021 for JavaScript, +0.698 for Go and +0.009 overall.

Five tests failed before the repair. The checker ran an external test despite
`-short`, missed a different error on the second run of a test, let `GOFLAGS`
hide a caller, stopped looking for callers when a package disappeared and
forgot the tasks after an incomplete search. All five now pass.

The same ten shop rules appear in all three languages. Two tests were on
the command line. Two more tested the changed code directly. Six tested an
invoice that called it. Both versions caught freight and deposit in every
language. Both caught all the other faults except minutes in Python and
JavaScript. In Go the new check also caught refund, cartons, balance, points,
overtime, seats and discount. Seats panicked and discount did not compile.
No earlier catch was lost on this set.

**All three misses came from a weak test we wrote.** The minutes patch
replaced the remainder by the quotient. At 61 minutes both give 1. At 62
they give 2 and 1. We kept 61 and counted the miss in each language.
These are ten examples repeated across languages. They do not measure how
often the check will catch faults in other projects.

## Older failures

Both versions named all the expected files in ten pytest summaries rebuilt
from the [published names](broken-results.jsonl). The summaries assume a
passing base. This exercises reporting only. The original task lists and
saved patches for backlog, backlog2 and final were missing. Discovery and
comparison with the actual base on those changes remain unverified.

## Replay of saved work

**Pending.** We checked that all 14 patches apply to their recorded bases.
The tests still need to run in the macOS sandbox. This replaces the missing
replay for the release decision. It cannot tell us how the checker would
handle the ten lost patches.

We took every ticket marked `clean: false` in the public and small studies
in `debt.jsonl`. All seven passed their hidden tests. The earlier grades
counted old tests that failed or went missing in files the agent or the
reference fix touched. One change lost six tests. A checker that only reads
failures may miss them. A clean grade says nothing about other files.

For each broken change we take the first unused clean change for the same
ticket, sorting both lists by ticket, study and run. Five pairs share one
ticket. These development cases cover three tickets. They tell us little
about other projects.

| Ansible ticket | Broken runs | Clean runs |
|---|---|---|
| `34db57a47f875d11` | small 2-weak | small 2-same |
| `c616e54a6e23fa56` | public 2-superpowers | public 2-alone |
| `f8ef34672b961a95` | public 1-alone, 1-forkwing, 1-mattpocock-skills, 1-superpowers and small 1-weak | public 1-low, 1-low-again and small 1-same, 1-small, 1-strong |

The [replay](../../bench/check_replay.py) gives both checkers the unit test
files the agent changed. Each checker finds related tests and compares
failures with the base. Each gets a fresh copy, no network and 25 seconds
including the copy and patch. The old checker is the same one as below.

Rules fixed before running the tests

- A catch needs exit 1 and `NEW FAIL`. Keep every old catch and every
  failing test name the old checker printed, even if a different test fails.
- Any nonzero exit on a clean change counts as an alarm. No new alarm,
  newly reported failure or new failing test name on clean changes is allowed.
- Keep timeouts, setup errors and uncertain results in the record. Any of
  them leaves the comparison open.

Run once outside any other sandbox, from the repository root on the Mac
with the saved studies. No model runs. The command prints the name of a
new file in `~/.cache/forkwing-bench/data/next` and exits nonzero for a
loss, a new alarm or an incomplete comparison.

```sh
python3.11 -m bench.check_replay
```

## Repeat the pairs

Use Python 3.11, Git, Node 20 and Go on PATH. We used macOS, Node 20.19.0
and Go 1.26.12. Python 3.11.18 ran the checker and Python 3.9.6 ran the
shop tests. The [generator](../../bench/check_patches.py)
builds temporary repositories. It needs no model. Choose a fresh output folder.
Run one language at a time. Replace `py` in the last two commands with `js`
and then `go`.

```sh
d="$HOME/.cache/forkwing-bench/data/next/check-repeat"
mkdir -p "$d"
git show 1cc21530441d5330d82cf8ae2c022dd630e84fd1f3c9bee52509141484c06011:skills/forkwing/scripts/check.py > "$d/old.py"
export GOCACHE="$d/go-cache" GOMAXPROCS=1 GOFLAGS=-p=1 GOPROXY=off GOTOOLCHAIN=local
go test -run '^$' testing
python3.11 bench/check_patches.py py "$d/old-py.jsonl" --script "$d/old.py"
python3.11 bench/check_patches.py py "$d/new-py.jsonl" --compare "$d/old-py.jsonl"
```

We ran all three old sets before the new sets. After timing, we changed how
`--all --model` counts a shared failure. The pairs use neither option.
For the separate reporting check run
`python3.11 -m unittest tests.unit.test_check.Check.test_saved_broken_file_names`.

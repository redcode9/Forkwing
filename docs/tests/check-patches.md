# Which broken changes did the check catch?

The old checker caught 20 of 30 broken changes. The new one caught 27.
All seven extra catches were in Go. Both let all 30 clean changes through.

**The release check is still open.** We could check the names in the ten
[older Ansible results](broken-results.md). We could not replay the original
changes from the files available here.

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

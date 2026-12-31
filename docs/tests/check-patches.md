# Which broken changes did the check catch?

**The new checker failed the [last Linux replay](#last-linux-replay).
It is not in this release.** We ship `1cc2153`. It caught 20 of 30 broken
shop changes and raised no alarms on 30 clean ones. The experimental
checker caught 27 with no alarms. All seven extra catches were in Go.

The ten [older patches](broken-results.md) are gone. We tried
[seven other broken changes](#replay-of-saved-work). Both checkers caught
one on the first replay. On the second, the revised checker caught six
and raised alarms on **all seven clean changes**. On the third it caught
none. Both checkers timed out 13 times each. On
[Linux](#six-minutes-on-linux), the revised checker and a copy of the old
one without its 40-file limit each caught six. The revised checker left
all seven clean changes open in the first two Linux runs, [five in the
third](#third-linux-run) and five again in the last replay.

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

After the second review we repeated all 60 again. The counts and the
three misses stayed the same. Median extra seconds were -0.026 for
Python, -0.0195 for JavaScript, +0.7495 for Go and -0.0095 overall.

After fixing the task lists, exit codes, untracked files and Go reports,
we ran all 60 again against the saved baseline. The checker caught 9 of 10
in each language, kept every earlier catch and raised no clean alarms.
The same three changes slipped through. Median extra seconds were +0.107
for Python, -0.061 for JavaScript, +0.7325 for Go and +0.093 overall.

After the repair for test files without evidence of a run, we repeated all
60 against the saved baseline. The checker caught 27 of 30, lost no catches
and raised no clean alarms. It missed minutes in all three languages again.
Median extra seconds were +2.3215 for Python, +1.431 for JavaScript,
+6.094 for Go and +2.780 overall. The machine was busy. We timed the
baseline earlier, so we cannot tell how much of the difference came
from the checker.

After the repair for deselected tests and wrappers, we ran the 60 changes
once more. We caught 9 of 10 in each language, missed minutes in each,
lost no catches and raised no clean alarms. Median extra seconds against
the saved baseline were +2.372 for Python, +4.4125 for JavaScript,
+13.3015 for Go and +5.379 overall. **Go did not pass the ten second
rule. Its release result is "not checked".** We ran the baseline earlier.
We cannot separate the cost of the checker from other work on the machine.

After the repair for changing timestamps, the 60 cases again gave 27
catches, no lost catches and no clean alarms. Median extra seconds were
+3.272 for Python, +2.2905 for JavaScript, +11.3185 for Go and +3.8965
overall. Go again exceeded ten seconds and remains "not checked".

After adding the source file, phase and full test names to the comparison,
we ran the same 60 cases in short batches against the saved baseline.
Each language caught 9 of 10 and missed minutes. We lost no catches
and saw no alarms on the 30 clean changes. Median extra seconds were
+1.3615 for Python, +0.1605 for JavaScript, +1.4385 for Go and +0.8395
overall. This faster run does not settle the earlier timing failures.
Go remains "not checked".

Five tests failed before the first repair. The checker ran an external test despite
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

All 14 patches applied to their recorded bases. This replay cannot tell
us how the checker would handle the ten lost patches.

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
failures with the base. Each gets a fresh copy. The Mac blocks network access. The first
three replays allowed 25 seconds including the copy and patch, plus cleanup.

Rules fixed before running the tests

- A catch needs exit 1 and `NEW FAIL`. Keep every old catch and every
  failing test name the old checker printed, even if a different test fails.
- Any nonzero exit on a clean change counts as an alarm. No new alarm,
  newly reported failure or new failing test name on clean changes is allowed.
- Keep timeouts, setup errors and uncertain results in the record. Any of
  them leaves the comparison open.

### Three replays of the same patches

| Replay | Checker | Catches | Clean alarms | Timeouts | Incomplete runs |
|---|---|---:|---:|---:|---:|
| First | `1cc2153` | 1/7 | 5/7 | 10/14 | 10/14 |
| First | `5369648` | 1/7 | 5/7 | 10/14 | 10/14 |
| Second | `1cc2153` | 1/7 | 5/7 | 10/14 | 12/14 |
| Second | `573d198` | 6/7 | 7/7 | 1/14 | 13/14 |
| Third | `1cc2153` | 1/7 | 7/7 | 13/14 | 13/14 |
| Third | `02d3085` | 0/7 | 7/7 | 13/14 | 14/14 |

Timeouts count as incomplete. A run can catch a fault and still leave other
tests unchecked. The second replay also records files left out of the search
and uncertain results that the first report did not count as incomplete.

#### First replay

**Both versions caught 1 of 7. Both raised five alarms on seven clean
changes.** The ten runs on `f8ef34672b961a95` timed out on each version.
That accounts for all five clean alarms. Both caught `small 2-weak` and
passed its control. Both passed both runs for `c616e54a6e23fa56`.
The original record is `check-replay-wgdr5i1w.jsonl`. A timeout left no
verdict. The comparison is inconclusive.

#### Second replay

The old checker timed out on the same ten patches. The revised checker
caught `small 2-weak` and all five broken changes for `f8ef34672b961a95`.
It returned `UNKNOWN` on `public 2-superpowers`. It kept every earlier catch
and failure name. Its one timeout was on the clean control `small 1-same`.

None of the seven clean controls produced `NEW FAIL`. All seven checks
were incomplete or uncertain. Each counted as an alarm under the rule.
Two alarms were new. On `small 2-same` a test name disappeared.
On `public 2-alone` two related groups returned UNKNOWN. The other five
clean controls had already timed out on the old checker. Only the comparison
on `small 2-weak` finished without gaps. **13 of 14 comparisons remain
incomplete.** The record is `check-replay-yfgmphvv.jsonl`.

The second replay used the [six second budget](#development-replay) for
related tests on each version of the code. It predates the changes to task
records, skip counts and installed files.

#### Third replay

From 15:22 to 15:33 the computer was busy with other work. Even the old
checker timed out on three changes it had finished twice before. We did
not record the load, so we cannot tell how much it affected either checker.

The old checker caught only `small 2-weak`. The revised checker timed out
on it and lost that catch. Its only run to return was `small 2-same`,
a clean change with a missing test name. Both raised seven clean alarms.
All 14 comparisons remain open. The record is `check-replay-fat4qyeq.jsonl`.
The recorded checker hash matches `02d3085`.

The [longer runs](#replay-command-and-limits) lifted the search limits on both checkers.

### Where the time went

The replay stopped the process after 25 seconds including setup. The ten
elapsed times on each side include cleanup and range from 27.44 to 28.63
seconds. We repeated `public 1-alone` in the same sandbox with timing
around the checker at `5369648` and a 44 second outer limit. The given
tests took 1.00 second. Finding related files took 2.67 seconds. The
checker picked 40, in groups of five. We list them below relative to
`test/units/`, without `.py`. Times are in seconds. A blank means the
group needed no comparison.

| Files | Patched | Base |
|---|---:|---:|
| parsing/yaml/test_objects, parsing/yaml/test_dumper, parsing/vault/test_vault_editor, parsing/vault/test_vault, parsing/yaml/test_loader | 2.15 | 1.99 |
| playbook/test_block, errors/test_errors, parsing/test_mod_args, playbook/test_collectionsearch, playbook/test_conditional | 0.79 | |
| playbook/role/test_include_role, parsing/test_ajson, playbook/test_play_context, parsing/test_dataloader, playbook/role/test_role | 0.89 | |
| playbook/test_helpers, playbook/test_included_file, cli/galaxy/test_collection_extract_tar, inventory/test_group, plugins/filter/test_mathstuff | 0.95 | |
| utils/test_vars, utils/test_encrypt, cli/galaxy/test_execute_list_collection, executor/module_common/test_module_common, config/test_manager | 1.54 | 1.64 |
| plugins/action/test_raw, plugins/cache/test_cache, plugins/inventory/test_script, executor/module_common/test_recursive_finder, plugins/action/test_gather_facts | 1.06 | 1.33 |
| cli/test_vault, template/test_templar, executor/test_task_executor, plugins/connection/test_connection, plugins/lookup/test_password | 3.22 | |
| plugins/connection/test_ssh, plugins/action/test_action, galaxy/test_collection, cli/test_galaxy, galaxy/test_collection_install | 2.74 | 4.00 |

No command hit its 12 second limit. The checker allowed 60 seconds for
related tests. Making the base took another 2.12 seconds. The replay ran
out of time before the checker could print any verdict. The longer probe
finished in the sandbox. It found four failures in `config/test_manager`,
one in `test_entry_as_vault_var` and three in `test_ensure_type_with_vaulted_str`.
Their mock could no longer accept the call to `decrypt`.

We reconstructed the choices for all ten patches. Each picked 40 files
and left 62 to 66 out. The five clean changes already named
`config/test_manager`. On the five broken changes it came 23rd or 25th.
The new order puts it third or fourth. The same 40 file limit now leaves
105 to 109 files out. Only the probe above measured each group's time.

### A green file with missing tests

In `public 2-superpowers`, the file
`test/units/executor/module_common/test_recursive_finder.py` was on the
command line. The patch removed `TestRecursiveFinder` and wrote new
functions. They passed. The old grade records six gone and six broken.
The six are the same tests. The reference fix kept these methods.

- `test_no_module_utils`
- `test_module_utils_with_syntax_error`
- `test_module_utils_with_identation_error`
- `test_from_import_six`
- `test_import_six`
- `test_import_six_from_many_submodules`

The reference dropped two other methods. The checker has no reference
fix. At `608602b` it reported all eight missing names and left the check open.
No choice of imports or data files could make pytest run a method that
was gone.

There is a cost. On the clean control `small 2-same` the same check flags
`test_get_cpu_info`. The patch split the test into several new ones.
We verified this by applying the saved test diffs and comparing definitions.
The original grade accepted the replacements. The checker cannot prove
they cover the old test. The development probe below confirms a new
clean alarm. This misses the release rule.

### Which files get a turn?

We kept the search for imports and their callers. We also search test
files for whole names of changed declarations, including the enclosing
Python class and function, and for data file names. A method can have
callers that never import its file. We borrowed the idea of following
names from [NameRTS](https://arxiv.org/abs/2605.25356). Our text search
also finds words in comments and unrelated uses of common names.

Changed tests go first. Direct matches come before callers one step
away. More distinct changed names come first, then more shared path
parts, then fewer imports. Files run in groups of up to five.
The checker lists unfinished groups and writes every skipped path to
`skipped.txt` in the logs.

On the shops, the rule added zero files to the 30 broken changes and
zero to the 30 clean ones. Each half still ran eight extra Python files,
eight JavaScript files and 14 Go packages.

We also took the ten most recent first-parent commits before
`b479adddce` that touched `lib/ansible/*.py`. For each tree we compared
`affected` at `5369648` and after this repair. We used the whole diff
against the first parent. We counted files before the limit, safety
checks and command selection. No Ansible tests ran for these counts.

| Commit | Before | After | Added |
|---|---:|---:|---:|
| 58d24584c0 | 0 | 0 | 0 |
| 8c213c9334 | 2 | 2 | 0 |
| 055871cbb8 | 2 | 5 | 3 |
| 112aa574f5 | 0 | 0 | 0 |
| 57b548598c | 0 | 0 | 0 |
| fe86a93482 | 2 | 22 | 20 |
| e22e103cdf | 1 | 7 | 6 |
| a77dbf0866 | 13 | 46 | 33 |
| 0690b68bd3 | 72 | 72 | 0 |
| 40591d5fbb | 0 | 0 | 0 |
| Total | 92 | 154 | 62 |

The local clone lacked five files. We read them from the public Ansible
commits and checked each Git object ID before using it in a temporary
copy. No candidate disappeared. A wider search can still displace a useful
file when the checker reaches its limit.

### Development replay

We used the same sessions again. We kept the 25 second limit, all 14
pairs of checker runs and the original rules. The repaired checker got
six seconds for related groups on each version of the code. That leaves
13 seconds for setup, the given tests, discovery and the base copy.
Skipped files or uncertain comparisons keep the result open even beside
a new failure.

We tried three individual patches in the sandbox. Times include cleanup.
All three comparisons are incomplete.

| Probe | Seconds | Result |
|---|---:|---|
| public 1-alone | 21.10 | Caught the four failures above. Ten related files finished, 30 missed the limit and 109 were left out. |
| public 2-superpowers | 21.94 | No catch. The given tests passed. Two related groups returned UNKNOWN. Ten related files ran and one was left out. |
| small 2-same | 8.56 | Clean alarm. The given tests passed and three related files ran. A missing test name left the check open with exit 1. |

The [second replay](#second-replay) followed these three probes.

### Six minutes on Linux

We ran the same 14 pairs twice on five free Linux machines. The second run
kept more error text. Both used Python 3.11, pytest 7.4.4 and the limits
and order below. The machines did not allow us to block network access.

| Run | Checker | Catches | New failures on clean changes | Clean exits | Incomplete runs |
|---|---|---:|---:|---:|---:|
| A | `1cc2153` without the 40-file limit | 6/7 | 0/7 | 7/7 | 12/14 |
| A | `608602b` | 6/7 | 0/7 | 0/7 | 14/14 |
| B | `1cc2153` without the 40-file limit | 6/7 | 0/7 | 7/7 | 12/14 |
| B | `608602b` | 6/7 | 0/7 | 0/7 | 14/14 |

Neither run lost a catch or a failing name. Neither timed out. Both missed
`public 2-superpowers`. On all seven clean changes the new checker returned
`INCOMPLETE` early. The old one exited zero even when it listed files it
had left out. The replay counts those gaps in the last column.

The Mac run stopped early. Its stop note says four pairs. The record
`check-replay-dfyr42_r.jsonl` contains five. Both caught `small 2-weak`,
`small 1-weak` and `public 1-forkwing`. Only the old checker exited zero
on the two clean changes, `small 1-same` and `small 2-same`. Neither called
a clean change a new failure.

#### Why the checks stayed open

- The vault tests raised the same NameError at different line numbers.
  The network facts assertion had the same values. Mock IDs changed
  between runs. Comparing whole tracebacks made these results UNKNOWN.
- The split in `small 2-same` lost the old name. The experimental guide asked the lead to report
  missing names even when the new tests pass. This also applies to the
  missed fault in `public 2-superpowers`.
- The Linux log stops after 150 selected lines per check. We reconstructed
  the search on `public 1-low`. All 14 paths were under `test/integration/targets`.
  The unit search also found an example script, the test runner's own
  `test.py` and a file of fixtures, `test_constants.py`. The Makefile for
  `validate-modules-unit` supplies its own import path.
- The five skips on the hardware change match `test_facts.py`. Two DragonFly
  tests lack a fact class. The base class and two generic network classes
  lack a collector. The log gives the count. We inferred the names from
  the source. The experimental checker asked pytest for names and reasons on both versions.

#### Third Linux run

The revised checker and the old one without its 40-file limit each
caught six of seven again. Both missed `public 2-superpowers`.
Neither reported a new failure on a clean change. The old checker exited
zero on all seven clean changes. The revised checker gave two clean exits.
Five checks stayed open. All five reported different times in the same
version assertion. One also reported 35 skips. The six catches also had
gaps, so 11 of the 14 checks on the revised checker were incomplete.

The five logs contain ten pairs of messages from that assertion.
After ignoring run times and memory addresses, all ten pairs matched.
The logs omit the source and phase. With matching pytest headings and
source files supplied for this check, all ten counted as old failures.
With a missing or different file, or a changed version number, all ten
stayed UNKNOWN.

#### Last Linux replay

**FAILED.** Before the run we required at least five of the seven clean
changes to get `CLEAN`, no new failure on a clean change and all six
earlier catches. The shop target stayed at 27 catches and zero alarms.
The new checker gave only two clean changes a `CLEAN` verdict.

| Checker | Broken caught | False alarms | Clean changes marked `CLEAN` | Target | Result |
|---|---:|---:|---:|---:|---|
| `1cc2153` without the 40-file limit | 6/7 | 0/7 | No such verdict | | Modified baseline |
| `0181c2f` (experimental) | 6/7 | 0/7 | 2/7 | 5/7 | FAILED |

Two free Linux machines each ran seven cases. Both checkers ran on the
same machine for each case, one after the other. We counted all 14
distinct patches in `replay-g/forkwing-replay-g-0.log` and
`replay-g/forkwing-replay-g-1.log`. We checked the recorded exits against
the verdicts and the names of new failures. Neither checker timed out.
Both missed `public 2-superpowers`. The new checker called it `CLEAN`.
It kept all six earlier catches and all the failing names.

We removed the old checker's limits of 40 related files per project and
60 seconds for related tests. In five of its six catches it ran 99 to 101
related files. We do not know how many it would catch with those limits.

The modified checker exited zero on all seven clean changes. It listed
untested files even on some zero exits. The replay found gaps in 12 of
its 14 runs. The new checker had gaps in 11 of 14. It marked only
`small 2-same` and `public 2-alone` clean among the controls. The other
five returned `INCOMPLETE` before the deadline. Under the [Linux rule](#replay-command-and-limits)
these count separately from alarms. None earned credit.

Old failures arose inside Python's own frozen modules. A last frame such
as `<frozen os>` has no project path. The new checker could not tell
whether the same failure occurred in both runs.

Review found two more faults in the new checker. It can confuse two tests
whose names differ only by a duration. An unreadable last frame can also
lead to a wrong comparison. We used these 14 cases repeatedly during
development. The next attempt needs fresh cases.

### Replay command and limits

We keep all 14 sessions and the rules for catches, lost failures and new
failure names. These are still development data. The short runs above
keep their original grades.

Run the sessions in order of the SHA-256 hash of the patch. Run the two
checkers one after the other. An even hash puts the old checker first,
an odd hash the new one. Record the order, CPU count and one, five and
15 minute load averages before and after each run.

Both get six minutes each, including the copy, patch, tests and base
comparison. The new checker uses `--full-related`. The old one lacks that
option. In its temporary copy we set only `MOST` and `RELATED` to
`sys.maxsize`. We record the hashes of the original and both scripts run.
There is no shorter time limit per test command.

On clean changes a nonzero exit still counts as an alarm. We list an
explicit `INCOMPLETE` without a new failure separately if the checker
returns before six minutes. It still leaves the comparison open. A timeout
or an incomplete result at the limit counts as an alarm. A new failure
counts even if other tests did not finish.

Allow **168 minutes** for 14 sessions times two versions times six minutes,
plus shared setup and cleanup. No model fees.

The script reads both checkers from Git at `1cc2153` and `0181c2f`.
Run once outside any other sandbox, from the repository root on the Mac
with the saved studies. No model runs. The command prints the name of a
new file in `~/.cache/forkwing-bench/data/next` and exits nonzero for a
loss, a new alarm or an incomplete comparison.

```sh
python3.11 -B -m bench.check_replay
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
git show 0181c2fd8258ca0467777812f1c8794d3dce6f6fb7aef5f775e27c2f3da8b5a5:skills/forkwing/scripts/check.py > "$d/new.py"
export GOCACHE="$d/go-cache" GOMAXPROCS=1 GOFLAGS=-p=1 GOPROXY=off GOTOOLCHAIN=local
go test -run '^$' testing
python3.11 bench/check_patches.py py "$d/old-py.jsonl" --script "$d/old.py"
python3.11 bench/check_patches.py py "$d/new-py.jsonl" --script "$d/new.py" --compare "$d/old-py.jsonl"
```

We ran all three old sets before the new sets. After timing, we changed how
`--all --model` counts a shared failure. The pairs use neither option.
For the separate reporting check run
`python3.11 -m unittest tests.unit.test_check.Check.test_saved_broken_file_names`.

# Real bugs in SymPy

Tasks we wrote ourselves were too easy to compare workflows. This check uses ten real issues from [SymPy](https://github.com/sympy/sympy), a project with about 2,100 files.

**Selection.** Before any agent ran we took the ten newest merged fixes, up to 22 December 2026, that close exactly one issue, change at least two source files and bring tests that fail before the fix and pass after it. The [list](../bench/manifests/real-bugs.json) has every commit and test name.

**Rules.** The agent gets the text of the issue and the code before the fix. It has no later history and no web access. A run passes if every test that proves the fix passes and no other test in those files breaks. The set can compare workflows only if an agent alone fixes two to eight bugs.

## Result

**No difference between Forkwing and Claude Code alone, and the set turned out to be unable to show one.** Claude Code 2.1.355 with Sonnet 5.6 ran each bug twice alone and once with Forkwing named in the prompt: 30 runs, $7.42.

| | Alone | Forkwing named |
|---|---:|---:|
| Passed | 8 of 20 | 4 of 10 |
| Mean tokens | 372,276 | 370,921 |
| Mean seconds | 139 | 159 |
| Tests broken | 0 | 0 |

| SymPy fix | Alone | Forkwing |
|---|---|---|
| [31728](https://github.com/sympy/sympy/pull/31728) | no, no | no |
| [31621](https://github.com/sympy/sympy/pull/31621) | yes, yes | yes |
| [31568](https://github.com/sympy/sympy/pull/31568) | yes, yes | yes |
| [30986](https://github.com/sympy/sympy/pull/30986) | no, no | no |
| [30963](https://github.com/sympy/sympy/pull/30963) | yes, yes | yes |
| [30882](https://github.com/sympy/sympy/pull/30882) | no, no | no |
| [30827](https://github.com/sympy/sympy/pull/30827) | no, no | no |
| [30800](https://github.com/sympy/sympy/pull/30800) | no, no | no |
| [30768](https://github.com/sympy/sympy/pull/30768) | yes, yes | yes |
| [30428](https://github.com/sympy/sympy/pull/30428) | no, no | no |

The [run records](real-bugs.jsonl) list every failed test.

## Why the same six bugs always fail

After the runs we read every failure and ran the example from each issue on all 18 failed changes. No score was changed.

| SymPy fix | What the hidden tests need that the issue does not say | Example from the issue |
|---|---|---|
| 30428 | One exact way to print a formula without `Mod` | Correct in 3 of 3 |
| 30827 | `distance` also accepts a plain tuple | Correct in 3 of 3 |
| 30882 | A return value of a private function | Correct in 3 of 3 |
| 30986 | A class importable from another module | Correct in 3 of 3 |
| 30800 | One exact internal form of unevaluated fractions | Cannot tell: its LaTeX is already right before the fix |
| 31728 | Changes to other functions of the module | Cannot tell: our check of its words also passes before the fix |

One run alone on 30986 also left a related wrong sign, which a hidden test caught. That is the only clear mistake we found in the 18 changes. The examples cover only what the issue shows, so they do not prove that the other changes are complete.

## What we learned

- Our rule (an agent alone fixes two to eight of ten) was not enough. It accepted a set in which the result was decided by the tests, not by the quality of the work. The next set also needs a check, before any run, that the issue states everything the tests require.
- We did not run Superpowers on this set. It would cost money and could not show a difference either.
- Ten bugs from one project cannot support a general claim.

Repeat it with [`bench/real_bugs.py`](../bench/real_bugs.py) and [`bench/real_bug_examples.py`](../bench/real_bug_examples.py), with a local SymPy clone.

## Second set: rules fixed before any run

The [second list](../bench/manifests/real-bugs-2.json) has 25 fixes from six other projects, merged after 1 November 2026.

1. A reviewer who sees only the issue and the hidden tests marks each bug as fair or unfair. Fair means that every correct solution of the issue passes. Only fair bugs are used. The verdicts are published before the first run.
2. Claude Code with Sonnet 5.6 tries every fair bug once, alone. The limit is $4 and 30 minutes per bug.
3. If it fails at least three bugs and at least 20% of them, we compare it with Forkwing and Superpowers on the same bugs. Otherwise the set has no room for a difference. We publish that and stop looking for harder tasks of this kind.
4. No score is changed after the runs. This set is used to improve Forkwing, so it cannot support a claim against another workflow.

Shell commands cannot reach the web or read the folders that hold the fixes. We checked this with the real command line tool.

**Screening result, before any run:** 3 of 25 bugs are fair: networkx 9092, scrapy 8472 and scrapy 8520. The list gives a reason for each verdict. One reviewer, a Sonnet model that saw no fix and no result, made them.

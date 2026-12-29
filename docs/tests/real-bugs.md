# Real bugs in SymPy

Tasks we wrote ourselves were too easy to compare workflows. This check uses ten real issues from [SymPy](https://github.com/sympy/sympy), a project with about 2,100 files.

**Selection.** Before any agent ran we took the ten newest merged fixes, up to 22 December 2026, that close exactly one issue, change at least two source files and bring tests that fail before the fix and pass after it. The [list](../../bench/manifests/real-bugs.json) has every commit and test name.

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

Repeat it with [`bench/real_bugs.py`](../../bench/real_bugs.py) and [`bench/real_bug_examples.py`](../../bench/real_bug_examples.py), with a local SymPy clone.

## Second set: rules fixed before any run

The [second list](../../bench/manifests/real-bugs-2.json) has 25 fixes from six other projects, merged after 1 November 2026.

1. A reviewer who sees only the issue and the hidden tests marks each bug as fair or unfair. Fair means that every correct solution of the issue passes. Only fair bugs are used. The verdicts are published before the first run.
2. Claude Code with Sonnet 5.6 tries every fair bug once, alone. The limit is $4 and 30 minutes per bug.
3. If it fails at least three bugs and at least 20% of them, we compare it with Forkwing and Superpowers on the same bugs. Otherwise the set has no room for a difference. We publish that and stop looking for harder tasks of this kind.
4. No score is changed after the runs. This set is used to improve Forkwing, so it cannot support a claim against another workflow.

Shell commands cannot reach the web or read the folders that hold the fixes. We checked this with the real command line tool.

**Screening result, before any run:** 3 of 25 bugs are fair: networkx 9092, scrapy 8472 and scrapy 8520. The list gives a reason for each verdict. One reviewer, a Sonnet model that saw no fix and no result, made them.

**Result:** Claude Code alone passed 1 of 3, for $1.10 ([records](real-bugs-2.jsonl)). Two failures are below the three that rule 3 needs, so we did not compare workflows on this set. Both failures repeat on every check:

- **scrapy 8472:** the change stopped the wrong warning, but it also silenced a correct one. This is a real mistake that a second reader could catch.
- **scrapy 8520:** the change accepts any scheme, as the issue asks. A hidden test wants the opposite for schemes without a handler. The reviewer had only been asked about the tests that prove the fix, and missed it.

Issues in public projects rarely state everything their tests need. We now use a benchmark that does.

## Third set: SWE-bench Pro

[SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) adds requirements and interfaces to each task. We drew [20 Ansible tasks](../../bench/manifests/swe-bench-pro.json) at random. Ansible runs here without containers. Only the tests published for each task count.

Rules, fixed before any run:

1. Claude Code with Sonnet 5.6 tries each task once, alone, with the same limits and no web access.
2. If it fails at least four of 20, we compare it with Forkwing and Superpowers on the same tasks. Otherwise we stop and publish that.
3. No score is changed after the runs.

The fixes were public before the model was trained, so it may remember some. That can hide a difference between workflows, and these are not unseen tasks. They cannot count for the [competitive gate](../older/comparison.md).

**Result:** Claude Code alone passed **20 of 20**, for $6.18 ([records](swe-bench-pro.jsonl)). It used 426,172 tokens and 75 seconds per task on average. No run read the hidden folders. By rule 2 we stop looking for a success advantage with this model. With 20 of 20, the agent alone fails at most 14% of such tasks (one-sided 95% bound), so a large advantage is not possible here.

## Next question: what does a workflow cost on the same tasks?

If success is equal, the cost of the workflow decides. The [efficiency screen](../older/comparison.md#efficiency-confirmation) asks for the same success and at least 15% fewer tokens than each competitor. We run the 20 tasks once with Forkwing installed but not named, and once with Superpowers 7.1.0, in one shuffled order. A plan is approved up to twice while no file has changed.

Fixed before the first of these 40 runs: we report every run. If Forkwing uses more than 85% of the tokens of Superpowers per success, the efficiency claim is not worth a full study. A lower value only justifies one. This pilot cannot prove the claim.

**Result:** all 60 runs passed. The 40 new runs cost $13.73 ([records](swe-bench-pro.jsonl)). No plan needed approval and no run read the hidden folders.

| 20 tasks, one run each | Claude Code alone | Forkwing installed | Superpowers 7.1.0 |
|---|---:|---:|---:|
| Passed | 20 | 20 | 20 |
| Mean tokens | 426,172 | 523,239 | 654,509 |
| Total price | $6.18 | $6.63 | $7.11 |
| Mean seconds | 75 | 102 | 153 |
| Median seconds | 69 | 78 | 81 |
| Runs that loaded a skill of the workflow | 0 | 0 | 20 |

| Ratio of totals, 95% interval over tasks | Tokens | Price | Time |
|---|---:|---:|---:|
| Forkwing / Superpowers | 0.80 (0.67 to 0.94) | 0.93 (0.83 to 1.04) | 0.67 (0.44 to 1.00) |
| Forkwing / alone | 1.23 (1.00 to 1.50) | 1.07 (0.97 to 1.20) | 1.36 (1.04 to 1.73) |
| Alone / Superpowers | 0.65 (0.51 to 0.81) | 0.87 (0.77 to 0.97) | 0.49 (0.33 to 0.82) |

What this means:

- **Forkwing used 20% fewer tokens than Superpowers.** This is under our 85% line, so a full efficiency study could be worth it. The interval reaches 0.94, so this pilot does not prove the claim. The price was only 7% lower, and that interval includes no saving. The median times are close, 78 and 81 seconds. A few long runs of up to 675 seconds explain most of the difference in the means.
- **Forkwing did not cause that saving.** It never loaded in these 20 runs. The agent alone used even fewer tokens. On well-specified tasks for one agent, no workflow was the cheapest choice.
- **Runs with Forkwing installed used 23% more tokens and 36% more time than the agent alone.** The cause is unknown. Forkwing made the first request 97 tokens longer (median), or about 1,100 tokens per run. The other extra tokens come from more model calls: 11.1 per run instead of 9.2. No command or file in these runs mentions Forkwing, so chance may explain them, but we cannot exclude an effect. The runs alone came from an earlier batch and could not receive an approval, so that comparison is weaker than the one with Superpowers.
- Superpowers loaded one skill in every run, for debugging or for writing tests first. It worked without questions here because the tasks state all requirements.

Limits: one project, one model, one run per task, and fixes that the model may remember.

## Smaller model on the same tasks

A smaller model may fail where Sonnet 5.6 did not. Rules, fixed before any run:

1. Claude Code with Haiku 5.5 tries each of the 20 Ansible tasks once, alone. The limits stay the same.
2. If it fails at least four, we run the same tasks with Forkwing called by name, with Superpowers 7.1.0, and alone a second time. These 60 runs go in one shuffled order. The second run alone shows how much results change by chance.
3. If it fails fewer than four, we stop and publish that.
4. A difference counts as a lead worth a new study only if Forkwing solves at least three tasks more than the better of the two runs alone. This set cannot prove an advantage.
5. We report every run and change no score.

**Result:** Haiku 5.5 alone passed **20 of 20** for $0.49 in total ([records](swe-bench-pro-haiku.jsonl)). It used 871,866 tokens and 84 seconds per task on average. No run read the hidden folders. By rule 3 we stop here. On well-specified single tasks a workflow has no failures to prevent, even with this small model.

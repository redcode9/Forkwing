# Real bugs in SymPy

Tasks we wrote ourselves were too easy to compare workflows. This check uses ten real issues from [SymPy](https://github.com/sympy/sympy), a project with about 2,100 files.

**Selection.** Before any agent ran we took the ten newest merged fixes, up to 22 December 2026, that close exactly one issue, change at least two source files and bring tests that fail before the fix and pass after it. The [list](../bench/manifests/real-bugs.json) has every commit and test name.

**Rules.** The agent gets the text of the issue and the code before the fix. It has no later history and no web access. A run passes if every test that proves the fix passes and no other test in those files breaks. The set can compare workflows only if an agent alone fixes two to eight bugs.

## Claude Code alone

Claude Code 2.1.355 with Sonnet 5.6 fixed **4 of 10**, for $2.50 in total. No run broke a test that passed before.

| SymPy fix | Passed | Proving tests passed | Seconds | Tokens | Price |
|---|---|---:|---:|---:|---:|
| [31728](https://github.com/sympy/sympy/pull/31728) | no | 1 of 5 | 97.5 | 461,734 | $0.27 |
| [31621](https://github.com/sympy/sympy/pull/31621) | yes | 1 of 1 | 20.8 | 130,435 | $0.08 |
| [31568](https://github.com/sympy/sympy/pull/31568) | yes | 1 of 1 | 122.5 | 424,567 | $0.23 |
| [30986](https://github.com/sympy/sympy/pull/30986) | no | 2 of 3 | 279.5 | 419,857 | $0.32 |
| [30963](https://github.com/sympy/sympy/pull/30963) | yes | 3 of 3 | 86.8 | 303,052 | $0.24 |
| [30882](https://github.com/sympy/sympy/pull/30882) | no | 0 of 1 | 183.3 | 545,355 | $0.26 |
| [30827](https://github.com/sympy/sympy/pull/30827) | no | 0 of 1 | 80.5 | 318,375 | $0.28 |
| [30800](https://github.com/sympy/sympy/pull/30800) | no | 0 of 5 | 100.5 | 383,393 | $0.26 |
| [30768](https://github.com/sympy/sympy/pull/30768) | yes | 2 of 2 | 218.1 | 360,123 | $0.23 |
| [30428](https://github.com/sympy/sympy/pull/30428) | no | 3 of 18 | 139.3 | 427,437 | $0.34 |

The set meets the rule, so we use it to look for a difference between workflows.

## Limits

- Some tests ask for more than the issue says. For example, 30827 asks for symbolic distance formulas without giving their exact form. No workflow may be able to pass such a test. A failure here does not always mean a wrong fix, and we did not change any score for this reason.
- Ten bugs from one project can show a large effect only. They cannot support a general claim.
- We will use this set to improve Forkwing. It is therefore not evidence against another workflow. That needs new bugs.

Repeat it with [`bench/real_bugs.py`](../bench/real_bugs.py) and a local SymPy clone.

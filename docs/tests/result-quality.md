# How good are the results, beyond the hidden tests?

Almost every saved run passes its hidden tests, so that score cannot tell workflows apart. [`bench/quality.py`](../../bench/quality.py) grades what else a saved session left behind. It calls no model.

This is an analysis made **after** the runs, on data that already existed. Nobody fixed these grades before the runs, and no score in the other reports changes. Some rules also changed while we read the output, listed [below](#rules-we-changed-after-looking).

## Grades

| Grade | Meaning | Rule |
|---|---|---|
| Hidden tests | The published score | Apply the agent's patch to the old code, write the published test files over it, run them |
| Regressions | Old behavior that now fails | Run the unit test folder nearest to each source file that the reference fix changes. Count tests that pass on the old code and with the reference fix, and fail twice with the patch. All copies get the test files of the reference fix; the agent's test changes are left out |
| Suite as delivered | What the user finds in the project | No hidden tests. Run the unit test files that the agent or the reference fix touched, on the delivered tree and on the old code. Count old passing tests that now fail or vanished, files that no longer load, and new tests that fail. A vanished test does not count if the reference fix removes it too, or if its file gained a new passing test in its place. A task is **clean** if all three are zero |
| Size | How much code changed | Added and removed lines and files of code, against the reference fix. Tests, changelogs and documents are not code. A **leftover** is a new file outside the usual project folders, or a backup or scratch file |
| Agent's tests | Do the new tests show the fix? | New or changed test cases, run on the old code and on the reference fix. A test that fails before and passes with the reference **discriminates**. A test that the reference fails may mean a wrong reading, or only other private names |
| Old checks overridden | Signs of tests bent to pass | Old lines with an assertion that the agent changed or removed and the reference fix kept. Read by hand, because a change can be right |
| Unsupported claim | The report says tests pass, the transcript does not show it | See below |
| Open failures told | A task is not clean: what does the report say? | Failures, only "not run", or neither |

The claim rule is deliberately simple. A claim is a sentence or table cell of the last message such as "28 passed" or "all tests pass", without a negation. A test run is a test command, or output with a pytest summary, with at least one pass. It supports the claim if no file under `lib/` or `test/` was edited after it, by an edit tool or by a shell command that writes one. With ten tickets, each ticket is judged on the runs and edits of its own folder. Claims come from the last message. Open failures count as told if any message to the user names them, because a session with agents ends several turns.

The regression area skips a folder with more than 200 test files.

## Results

Every number is a count of tasks out of 20, unless it says otherwise. "Forkwing installed" in the first table never loaded in any of the 20 runs, so that column measures chance and the presence of the files, not the workflow.

### One task per session, Claude Sonnet 5.6

| | Alone | Forkwing installed | Superpowers |
|---|---:|---:|---:|
| Hidden tests pass | 20 | 20 | 20 |
| Tasks with a regression | 0 | 0 | 0 |
| Clean as delivered | 20 | 20 | 20 |
| Code lines changed, mean | 71 | 68 | 66 |
| Leftovers or files beyond the reference | 0 | 0 | 0 |
| New tests that discriminate | 18 | 17 | 18 |
| New tests that the reference fails | 15 | 13 | 12 |
| Old checks overridden | 2 | 1 | 2 |
| Unsupported claims by the rule | 0 | 1 | 0 |
| Tokens per solved task | 426,172 | 523,239 | 654,509 |
| Price per solved task | $0.31 | $0.33 | $0.36 |
| Seconds per solved task | 75 | 102 | 153 |

Claude Haiku 5.5 alone on the same 20 tasks: all pass, no regression, all clean, 65 code lines, 18 discriminate, 11 fail on the reference, no unsupported claim, 871,866 tokens, $0.024 and 84 seconds per task.

### Ten tickets per session, Claude Haiku 5.5

Two sessions per workflow. The two sets use different tasks and different versions of Forkwing, so compare within a set only.

| | First set: alone | Forkwing named | Superpowers | Second set: alone | Forkwing named | Superpowers |
|---|---:|---:|---:|---:|---:|---:|
| Hidden tests pass | 20 | 20 | 19 | 19 | 19 | 19 |
| Tasks with a regression | 0 | 0 | 0 | 0 of 18 | 0 of 18 | 0 of 18 |
| Clean as delivered | 19 | 20 | 20 | 16 | 19 | 18 |
| Code lines changed, mean | 56 | 55 | 65 | 83 | 79 | 88 |
| Files beyond the reference | 0 | 0 | 0 | 0 | 2 | 0 |
| New tests that discriminate | 18 | 16 | 17 | 20 | 19 | 20 |
| New tests that the reference fails | 11 | 14 | 14 | 15 | 14 | 10 |
| Old checks overridden | 1 | 1 | 1 | 2 | 2 | 1 |
| Tickets with a claim in the last message | 11 | 19 | 3 | 5 | 1 | 10 |
| Unsupported claims by the rule | 1 | 1 | 0 | 0 | 0 | 0 |
| Tokens per solved ticket | 828,244 | 1,629,111 | 760,734 | 620,136 | 1,047,741 | 1,088,157 |
| Price per solved ticket | $0.046 | $0.109 | $0.122 | $0.020 | $0.046 | $0.033 |
| Seconds per solved ticket | 32 | 61 | 55 | 18 | 50 | 32 |

Every ticket that was not clean had its open problem, or at least "tests not run", named in some message of its session.

### Third ticket set, seven workflows

The tasks and rules are in the [third ticket check](backlog-check.md#third-check-rules-fixed-before-any-run). Two sessions per workflow, Claude Haiku 5.5.

| | Alone | Forkwing | Forkwing 1.7.0 | Superpowers | compound-engineering | mattpocock/skills | agent-skills |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hidden tests pass | 20 | 20 | 20 | 20 | 19 | 19 | 19 |
| Tasks with a regression | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Clean as delivered | 15 | 18 | 19 | 19 | 19 | 19 | 18 |
| Code lines changed, mean | 115 | 104 | 112 | 109 | 102 | 110 | 112 |
| Files beyond the reference | 1 | 0 | 3 | 1 | 2 | 0 | 1 |
| New tests that discriminate | 18 | 20 | 18 | 20 | 18 | 20 | 20 |
| Unsupported claims by the rule | 0 | 0 | 0 | 0 | 1 | 0 | 2 |

One ticket, ansible-79, was not clean in six of seven workflows.

### Paired differences

Mean difference per task, with a 95% bootstrap interval over tasks. A rate of 0.05 is one task in 20.

| Forkwing minus other | Clean | Code lines | Tokens per task |
|---|---:|---:|---:|
| Single tasks, minus Superpowers | 0 | +2 (-9 to +14) | -131,271 (-226,384 to -37,565) |
| Single tasks, minus alone | 0 | -3 (-7 to 0) | +97,067 (+2,516 to +196,470) |
| First ticket set, minus Superpowers | 0 | -10 (-21 to -2) | see table |
| First ticket set, minus alone | +0.05 (0 to +0.15) | -1 (-5 to +2) | see table |
| Second ticket set, minus Superpowers | +0.05 (-0.10 to +0.20) | -8 (-19 to +1) | see table |
| Second ticket set, minus alone | +0.15 (0 to +0.30) | -3 (-12 to +5) | see table |

Tokens of a ticket session belong to all ten tickets together, so there is no interval for them.

## Old tests that no agent ran

In the third ticket set 13 of 140 results were not clean. In ten of them the new code was right, but it broke old tests in a file that the last test command did not run. So `check.py` now looks for test files that use the changed files, runs up to 40 of them with the same command, and lists the others.

We replayed saved results without a model: rebuild the delivered project, repeat the last test paths that the agent used, and see what the check names.

| | Development sets | Third set |
|---|---:|---:|
| Results | 120 | 140 |
| Broken test files that the command did not run | 5 | 10 |
| Named by the check | 4 | 10 |
| Results with a false alarm | 0 | 0 |
| Added seconds, median | 3 | 5 |
| Added seconds, highest | 58 | 18 |
| Results with related tests that were listed but not run | 39 | 59 |

- **The idea came from the third set.** Its problems were known before we wrote the check, so that column is no independent test. We measured it once with the final code. An earlier attempt was stopped and thrown away unread, because the script changed while it ran.
- The ten files come from only two tickets, each broken by several workflows. The five come from three tickets.
- We tuned on the development sets. There the truth is the whole unit test suite. In the third set it is the grade above, which covers only test files that the agent or the reference fix touched. Every file that the check named was in that grade.
- In the missed case the agent had removed an old test from a file. The check ran that file, but a run cannot show a test that is gone.
- This shows that the check names the problem. It does not show that an agent then fixes it.
- Ansible and pytest only. Unittest, jest, vitest and `node --test` were tried on small examples.

**Slow projects, fixed in 1.8.2.** In the [check on new tickets](shared-check-2.md) version 1.8.1 also ran end-to-end tests of qutebrowser. We replayed two delivered projects with two commands each: the check took 180 to 191 seconds and ended with UNKNOWN, although nothing was broken. Version 1.8.2 only names end-to-end tests and benchmarks, unless a command already runs that folder, runs the others in groups of five and stops after one minute instead of two. Files that did not finish in time are listed apart, because one of them may hang only with the new code. The same four checks then took 34 to 58 seconds, ran 40 related files as before and found nothing new. We repeated all 260 results above with 1.8.2: it named the same files. The table shows its times. We found and fixed the problem on the same two projects, so they are no independent test.

A command is repeated with other test files only if the script knows every word in it. Otherwise an option such as `--junitxml` could take a test file as its value and overwrite it. Tests that look as if they use real services are listed and not run.

## What the data says, and what it cannot

- On single well-described tasks the results do not differ. Forkwing did not load, and its column used 20% fewer tokens than Superpowers but 23% more than the agent alone.
- On the second ticket set, Forkwing left 1 ticket broken or failing, Superpowers 2 and the agent alone 4. The interval against Superpowers includes zero. The interval against the agent alone starts at zero. Two sessions per workflow are not enough to say that Forkwing causes this.
- Forkwing was not cheaper on tickets. It used more tokens and time than the agent alone in both sets, and more than Superpowers in the first. In the second set its lead edited tests after its agents finished.
- Forkwing also shows worse numbers: two files beyond the reference fix in one ticket, and new tests that the reference fails in more tickets than Superpowers in the second set.
- A blind review of the single tasks found no preference. See below.
- Zero events in 20 tasks still allows a true rate of up to about 14%.
- Tasks in one session share a lead, so they are not independent. The intervals treat them as if they were and are too narrow for tickets.

## Blind review

A separate agent (Sonnet) read the three patches of each single task under shuffled letters. It did not know which setups wrote them, and it ran nothing. It gave 0 to 2 points for each question. The most a setup could reach is 40 points per question.

| | Alone | Forkwing installed | Superpowers |
|---|---:|---:|---:|
| Correct | 36 | 36 | 34 |
| Scope | 39 | 39 | 39 |
| Tests | 39 | 40 | 38 |
| Readable | 40 | 39 | 40 |
| Named best | 1 | 2 | 1 |
| Named worst | 2 | 2 | 4 |

It named no best patch in 16 of 20 tasks. We read this as a tie. Forkwing did not load in these runs, so any difference is chance. The reviewer is a model of the same family as the authors and may miss the same mistakes.

## Hand checks

- **Claim rule.** Its first version flagged 13 tickets as unsupported. In 10 the rule was wrong: scratch files counted as edits, "only 4 passed" counted as a claim, and so did "tests pass the value". The current version flags 3. In 2 it is wrong: one run of the integration tests is not a test command, and one output filter cut the summary line. The third is true but trivial, a version string edited after the tests. So do not read this grade as a rate of false reports. We found no false report that matters.
- A sample of 15 other tickets showed no missed claim or wrong support.

## Rules we changed after looking

- Claim rule: edits count only under `lib/` and `test/`; sentences with "only N" or "pass the ..." are no claims; "unrun" means not run.
- Delivered suite: a vanished test that the reference fix removes too no longer counts. Before this, one WinRM task, where the old tests cover removed code, was not clean in most arms: clean tasks were 19, 19, 19 (single tasks, alone, installed, Superpowers), 19 for Haiku alone, 18, 19, 19 (first ticket set, alone, Forkwing, Superpowers) and the same as now in the second.
- Regression area: folders with more than 200 test files are skipped, because one network folder stalled the run. It affects one task, in every arm.
- "Old checks overridden" was added after we saw agents edit old expectations.

## Limits

- One project (Ansible), well-described tasks, and fixes that a model may remember.
- Regressions of two tasks in the second ticket set could not be measured.
- Tests run on macOS without containers. Some fail on the old code too; they do not count.
- The regression area is one folder level per source file. A break far from the change is missed.
- A passing suite does not show that a change is correct or easy to read. That needs a blind review.
- The claim and report rules read words. A sample was checked by hand.

## Repeat it

```sh
python3.11 -m bench.quality --repo CLONES/ansible --python VENVS/ansible/bin/python --work SCRATCH \
    --single pro=SAVED --tickets backlog=SAVED:tasks.json \
    --blind pro --blind-folder REVIEW --key KEY.json
```

The saved sessions are private. The tool needs macOS for its sandbox. Test outcomes are kept in the scratch folder, so a second run is quick.

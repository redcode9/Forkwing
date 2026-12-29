# Several tickets, one repository

The [ten-ticket check](backlog-check.md) gives every ticket its own copy of the project. That is artificial. A team has one checkout: two tickets may need the same file, a test run sees another ticket's half-finished edit, and there is one test cache. This check gives one agent session several real tickets in one repository. [See the result](#result-forkwing-was-faster-and-used-fewer-tokens).

## Setup

[`bench/shared_check.py`](../../bench/shared_check.py) takes a later commit of Ansible that contains several fixes of SWE-bench Pro tasks. It undoes those fixes and their tests. The agent gets this state as a new repository with one commit, so the history shows no fix. The tickets are in `tickets/`. The request says how many there are and that nobody can answer questions. It does not mention agents, parallel work or a workflow.

The modes are the same as in the ten-ticket check: the agent alone, Forkwing installed, Forkwing called by name and Superpowers 7.1.0. The agent cannot use the web, and it cannot read the Ansible clone, the task file or the results.

## How the bundles were chosen and validated

For each commit that a task starts from, and the newest commit of the clone, we undid all earlier tasks, newest first, and kept each one that undoes without a conflict, with a three-way merge where later changes are close by. We picked the commit with the most tasks, removed those tasks and repeated while a commit had at least three.

Then tests decided, without any model. The hidden tests are the task's test files as they are at the later commit. A task stays only if all of this holds:

1. All its published failing tests fail with every task of the bundle open.
2. They pass at the later commit, with all fixes.
3. They pass when only its own fix is restored. So no ticket depends on another one.

When a task is dropped, the rest of the bundle is tested again. Each test file runs on its own. The [manifest](../../bench/manifests/shared-check.json) lists the commits, the task ids, hashes of the task data and of the starting state, the test names, the source files that several fixes change and the dropped tasks with their reasons. It holds no task text and no patch.

**What came out.** Four bundles with 13 tickets:

| Bundle | Tickets | Source files that several fixes change |
|---|---|---|
| shared-1 | 4 | none |
| shared-2 | 3 | none |
| shared-3 | 3 | none |
| shared-4 | 3 | `lib/ansible/vars/manager.py` (two tickets) |

The search first gave sets of 7, 3, 3, 3 and 3. Three tasks of the first set failed validation, and one set of three lost all its tasks. The other set without shared files was replaced by shared-4: the same later state holds the only two tasks we found that change the same source file and can be undone together. 60 of the 82 Ansible tasks share a source file with some other task, but later changes to the same lines mostly prevent undoing both.

Without any model, a session that changes nothing scores no ticket on any bundle, and one that writes the reference source files scores all 13 and breaks no test.

## Rules, fixed before any run

1. Sonnet 5.6 in Claude Code works on every bundle alone, with Forkwing called by name and with Superpowers, once each, in one shuffled order. The limit is 90 minutes and $12 per run.
2. A ticket counts only if all its published tests pass with the hidden test files.
3. We also count the tests that fail although they passed at the start and pass after all reference fixes. They come from every hidden test file of the bundle. A test that fails when only one fix is restored is not counted, because a partial solution may break it.
4. We report edits outside the tickets' areas: files that no reference fix changes, apart from tests and changelogs. This is a rough sign, since a good solution may differ from the reference.
5. We report seconds, tokens, cost and agents started for every run.
6. Forkwing is better on this check only if it solves at least as many tickets as each other mode over all bundles, breaks no more tests, and solves at least two tickets more or takes at least 25% less time than the agent alone.
7. We report every run and change no score.

## Result: Forkwing was faster and used fewer tokens

Twelve sessions with Sonnet 5.6 on 23 December 2026. We called Forkwing by name.

| Workflow | Tickets solved | Broken tests | Seconds per bundle | Seconds in total | Tokens | Cost | Agents started |
|---|---|---|---|---|---|---|---|
| Agent alone | 13/13 | 0 | 214, 307, 412, 313 | 1,246 | 7,834,465 | $3.47 | 0, 0, 0, 0 |
| **Forkwing 1.8.0** | 13/13 | 0 | 124, 168, 118, 110 | 520 | 4,650,662 | $3.22 | 4, 3, 3, 2 |
| Superpowers 7.1.0 | 13/13 | 0 | 352, 409, 404, 375 | 1,541 | 9,199,272 | $3.69 | 0, 0, 0, 0 |

Every workflow solved every ticket and broke no test, so rule 6 is met by time. Forkwing took 58% less time than the agent alone and 66% less than Superpowers. It used 41% and 49% fewer tokens. The price differs less, by 7% and 13%. In each of the four bundles Forkwing was the fastest and used the fewest tokens. All runs are in the [records](shared-check.jsonl) and cost $10.38 together.

**What differed.** Only Forkwing started agents. The private log of shared-4 shows that it gave the two tickets for the same file to one agent. The other two workflows worked in one session without agents. We did not test whether this alone explains the difference.

**These tickets are not unseen.** Twelve of the 13 were part of earlier checks, and five of them belong to the groups on which we tried changes to the skill. The skill says nothing about them, and each session starts without memory. Still, this result cannot count for the [competitive claim gate](../older/backlog.md#competitive-claim-gate). The [repeat on new tickets](shared-check-2.md) found a smaller difference in time and no winner by the same rule.

**Another model and setup gave another result.** With Haiku 5.5 on [ten tickets](backlog-check.md#third-result-much-faster-than-170-level-with-superpowers) all three workflows started agents by themselves. There Forkwing was level with Superpowers and slower than the agent alone.

**Edits outside the tickets' areas** (rule 4): four files for Forkwing, three for each of the others. Most are the same files.

**Not measured.** We did not grade whether the agents' own tests are left clean, as in the [quality check](result-quality.md).

## Run it

Keep the task file and the results in private folders. Name every other folder with a copy of Ansible after `--hide`.

```sh
python3.11 -m bench.shared_check run --clones CLONES --venvs VENVS --tasks TASKS/all.json \
  --output PRIVATE --superpowers SUPERPOWERS --modes without named superpowers \
  --model claude-sonnet-5-6 --most 12
```

To check the bundles again, use `validate` with `--candidates`, a list of commits and task ids, and `--manifest` for the new file. Tests run in the macOS sandbox, with Python 3.11.

## Limits

- Only one bundle has two fixes in the same source file. The other three share the checkout and the test runs, not code.
- Few bundles and few tickets. Times vary a lot. These runs cannot prove an advantage.
- Ansible only, one language, one kind of test.
- The tickets were not filed together. Their fixes were made at different times and are put back into one later state, so they overlap less than the work of a team may.
- The hidden tests come from the later commit, not from the day of the fix.
- A model may know these public fixes from training. A copy of Ansible elsewhere on the machine would not be hidden from it.
- Twelve of the 13 tasks were used in our earlier checks.
- Tests that need the network or Linux do not run, so some regressions can go unseen.

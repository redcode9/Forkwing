# Several tickets, one repository: two other projects

The [first check](shared-check.md) favored Forkwing, but it used only Ansible, and twelve of its 13 tickets were part of earlier checks. This check repeats it on Open Library and qutebrowser. No run of ours has used these tickets.

**Status:** run on 23 and 24 December 2026. [See the result](#result-every-ticket-solved-by-all-forkwing-fastest-in-total-but-no-win-by-our-rule).

## Setup

The setup is the one of the [first check](shared-check.md#setup), with these differences:

- Each project has its own clone and Python environment.
- Forkwing is the version that will become the next release. It also runs [old tests that use the changed files](result-quality.md#old-tests-that-no-agent-ran).
- Every session also gets a grade for what it left behind, see rule 4.

## Bundles

The search and the validation are the ones of the [first check](shared-check.md#how-the-bundles-were-chosen-and-validated). A bundle needs at least three tickets, and no ticket is used twice. Ten candidates gave three bundles with 12 tickets:

| Bundle | Tickets | Source files that several fixes change |
|---|---|---|
| openlibrary-1 | 4 | none |
| openlibrary-2 | 4 | `openlibrary/catalog/add_book/__init__.py` (two tickets) |
| qutebrowser-3 | 4 | none |

The other seven candidates failed validation. Most of their fixes cannot be put back alone, or their tests need something that this machine does not have. The [manifest](../../bench/manifests/shared-check-2.json) lists every dropped ticket with its reason. We wanted four bundles or more and did not find them.

**Control without a model.** A session that changes nothing solves no ticket and breaks nothing. One that only writes the reference source files solves all 12. The grade of rule 4 then names the old tests that the reference fixes would have had to update, as it should.

## Rules, fixed before any run

1. Sonnet 5.6 in Claude Code works on every bundle alone, with Forkwing called by name and with Superpowers 7.1.0, twice each, in one shuffled order. That is 18 sessions. The limit is 90 minutes and $12 per session. We expect about $16 in total.
2. A ticket counts only if all its published tests pass with the hidden test files.
3. We count the tests in the hidden test files that fail although they passed at the start and pass after all reference fixes.
4. After the sessions we run every unit test file of the project on its own, twice on the start, on the reference and on each delivered project, without hidden tests. We count old tests that now fail, old tests that are gone and new tests that fail. A test does not count if its two runs differ or if the reference breaks or removes it too. The browser engine in the qutebrowser tests runs without its own sandbox, in the sessions too, because it cannot start inside ours. A [small file](../../bench/no_window_prompt.py) in the test environment also stops macOS from asking to reopen windows after a crashed test, because that question blocks every later test.
5. We report seconds, tokens, cost, agents started and edits outside the tickets' areas for every session.
6. Forkwing is better on this check only if it solves at least as many tickets as each other mode, breaks no more tests by rules 3 and 4, and solves at least two tickets more or takes at least 25% less time than the agent alone.
7. We compare with Superpowers in the same way and name it if Superpowers wins.
8. A session that stops because of a limit of the account or the network is repeated once and named here. Any other failure counts as it is.
9. We report every session and change no score. The skill does not change between the first and the last session.

## Result: every ticket solved by all, Forkwing fastest in total but no win by our rule

Eighteen sessions with Sonnet 5.6 on 23 and 24 December 2026, for $18.65. We called Forkwing by name. No session failed or was repeated.

| Workflow | Tickets solved | Broken, lost or failing tests | Time | Tokens | Cost |
|---|---:|---:|---:|---:|---:|
| Agent alone | 24/24 | 0 | 41.0 min | 11.3M | $6.19 |
| **Forkwing 1.8.1** | 24/24 | 0 | 35.4 min | 11.4M | $6.55 |
| Superpowers 7.1.0 | 24/24 | 0 | 46.3 min | 13.4M | $5.91 |

**By rule 6 Forkwing is not better.** It took 14% less time than the agent alone, and the rule asks for 25%. It took 24% less than Superpowers, which misses the same mark. It used as many tokens as the agent alone and 15% fewer than Superpowers, and it cost the most. Superpowers does not win by rule 7 either.

Seconds of each session:

| Bundle | Agent alone | Forkwing | Superpowers |
|---|---|---|---|
| openlibrary-1 | 298, 269 | **135, 151** | 223, 277 |
| openlibrary-2 | 266, 307 | 212, 307 | 248, 306 |
| qutebrowser-3 | 983, 336 | 644, 676 | 564, 1,160 |

- **Forkwing was clearly faster only on openlibrary-1.** There it started four agents each time.
- **In one session on openlibrary-2 it started no agent** and took as long as the others. The other two workflows never started one.
- **On qutebrowser the time shows how many tests an agent chose to run.** Two commands that ran most of the unit tests took 11 of the 16 minutes of the longest session without a workflow. Without that one session the agent alone would be the fastest there. In the two Forkwing sessions the slowest check command took 201 and 237 seconds. Part of that came from the new search for old tests, which also ran an end-to-end test that starts the whole browser. [1.8.2 fixes this](result-quality.md#old-tests-that-no-agent-ran).
- **The quality is the same.** The grade of rule 4 covered about 2,200, 2,700 and 8,500 tests for each delivered project and named nothing. The old test problem that 1.8.1 looks for did not come up in any workflow, so this check says nothing about that feature.
- **Edits outside the tickets' areas:** two files for Forkwing, four for the agent alone, two for Superpowers.

All runs and grades are in the [records](shared-check-2.jsonl). In 11 sessions the automatic flag `leak` is true, because the log names a folder that was hidden from the agent. We looked at each case: Claude Code had saved a long output of that same session there and printed the path. No log names a folder with fixes, hidden tests or other results.

**One repair after the sessions.** The grade command stopped after the first bundle, because it could read the list of sessions only once. We fixed that, added a test and graded the other two bundles. No rule and no session changed. While the first session ran, we also did light work on the same Mac.

## Limits

- Three bundles are few. Two sessions of one bundle are not independent. This check cannot prove an advantage for other work.
- Two Python projects, one model, one host.
- The tickets were not filed together. Their fixes are put back into one later state, so they overlap less than the work of a team may.
- A model may know these public fixes from training.
- Tests that need the network, a service or Linux do not run, so some breaks can go unseen.

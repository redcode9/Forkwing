# Several tickets, one repository: two other projects

The [first check](shared-check.md) favored Forkwing, but it used only Ansible, and twelve of its 13 tickets were part of earlier checks. This check repeats it on Open Library and qutebrowser. No run of ours has used these tickets.

**Status:** prepared, not run yet.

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

The other seven candidates failed validation. Most of their fixes cannot be put back alone, or their tests need something that this machine does not have. The [manifest](../bench/manifests/shared-check-2.json) lists every dropped ticket with its reason. We wanted four bundles or more and did not find them.

**Control without a model.** A session that changes nothing solves no ticket and breaks nothing. One that only writes the reference source files solves all 12. The grade of rule 4 then names the old tests that the reference fixes would have had to update, as it should.

## Rules, fixed before any run

1. Sonnet 5.6 in Claude Code works on every bundle alone, with Forkwing called by name and with Superpowers 7.1.0, twice each, in one shuffled order. That is 18 sessions. The limit is 90 minutes and $12 per session. We expect about $16 in total.
2. A ticket counts only if all its published tests pass with the hidden test files.
3. We count the tests in the hidden test files that fail although they passed at the start and pass after all reference fixes.
4. After the sessions we run every unit test file of the project on its own, twice on the start, on the reference and on each delivered project, without hidden tests. We count old tests that now fail, old tests that are gone and new tests that fail. A test does not count if its two runs differ or if the reference breaks or removes it too. The browser engine in the qutebrowser tests runs without its own sandbox, in the sessions too, because it cannot start inside ours. A [small file](../bench/no_window_prompt.py) in the test environment also stops macOS from asking to reopen windows after a crashed test, because that question blocks every later test.
5. We report seconds, tokens, cost, agents started and edits outside the tickets' areas for every session.
6. Forkwing is better on this check only if it solves at least as many tickets as each other mode, breaks no more tests by rules 3 and 4, and solves at least two tickets more or takes at least 25% less time than the agent alone.
7. We compare with Superpowers in the same way and name it if Superpowers wins.
8. A session that stops because of a limit of the account or the network is repeated once and named here. Any other failure counts as it is.
9. We report every session and change no score. The skill does not change between the first and the last session.

## Limits

- Three bundles are few. Two sessions of one bundle are not independent. This check cannot prove an advantage for other work.
- Two Python projects, one model, one host.
- The tickets were not filed together. Their fixes are put back into one later state, so they overlap less than the work of a team may.
- A model may know these public fixes from training.
- Tests that need the network, a service or Linux do not run, so some breaks can go unseen.

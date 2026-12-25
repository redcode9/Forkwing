# Does Forkwing leave fewer broken tests behind?

**We cannot show it, and we did not pay for a test that could not show it either.** But today's `check.py` names every broken file that we found.

## What we counted

We took 180 saved results of Haiku 5.5: 60 Ansible tickets from SWE-bench Pro, each done by the agent alone, with Forkwing and with Superpowers, ten tickets per session. For every result we ran the old code, the reference fix and the delivered code against the unit tests of the whole project. No model ran for this.

A result is **broken** if an old test passes on the old code, but fails twice or is gone after the agent's work. It does not count if the reference fix breaks or removes the test too.

| Way of working | Tickets we could grade | Broken |
|---|---:|---:|
| Agent alone | 59 | 4 |
| Forkwing | 59 | 2 |
| Superpowers | 59 | 2 |

One of these tickets was broken by all three. This difference is far too small for a claim. Even if Forkwing never broke a ticket that the agent alone kept whole, a fair test at this rate would need about 200 tickets for each way of working.

So we dropped a paid test of 110 tickets that we had already planned. An independent review found that its measure was unfair too: it looked mainly at test files that the agent or the reference fix had touched, and a break elsewhere stayed invisible. The [grades of the earlier checks](result-quality.md#grades) have the same limit.

## Would the check have named them?

We rebuilt the 8 broken results and gave today's `check.py` one command: the test files that the agent had touched. It named the broken files in all 8 of 8. In 6 of them a broken file was one that the agent had not touched.

Example: in ticket `ansible-46` the agent alone removed the name `SERVER_DEF` from the code. An old test file still imports it and no longer loads. A session with an early Forkwing made the same mistake. Its version did not yet look for such files, today's version does:

```
OK       [1] python -m pytest -q test/units/config/test_manager.py test/units/galaxy/test_collection.py
NEW FAIL [related] python -m pytest --continue-on-collection-errors -q test/units/galaxy/test_token.py ...
    new: test/units/galaxy/test_token.py - E   ImportError: cannot import name 'SERVER_DEF' ...
```

## Limits

- The 8 results come from only 5 tickets, and one of them, `ansible-79`, gave us the idea for this part of the check. This is no independent test.
- The check names a problem. This does not show that an agent then repairs it.
- The results of Forkwing come from versions before 1.8.0 was finished. The three ways ran in few sessions, two for each group of twenty tickets.
- One ticket has no grade, because its unit tests give no result on our computer, even with the old code.
- We left out one test file that stops pytest on Python 3.11 with any code. Tests for network devices ran only for tickets that change that part, and only in the folders next to it, because they wait for up to half an hour. Both rules are the same for all ways of working.
- New tests of the agents that fail are not counted. Some fail only because of our computer.

Every result is in [`broken-results.jsonl`](broken-results.jsonl). [`bench/broken_results.py`](../bench/broken_results.py) made it.

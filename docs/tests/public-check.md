# Public tickets, five ways of working

We did not write these tickets and we do not judge them. They are real bugs and wishes from [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) by Scale AI, and its hidden tests decide what counts as solved. But we ran the sessions ourselves. Nobody else has repeated them yet, so this is a public test and not an independent one. [Repeat it](#repeat-it) and tell us if you see something else.

## Result

**Half the price of Claude Code alone on these 20 tickets.** Asked to keep costs low, Forkwing 1.12.0 solved 20 for $2.08. Claude Code alone solved 19 for $5.52 in the original comparison. Without the low-cost request, Forkwing solved 19 for $6.04.

We ran each list of ten Ansible tickets once per configuration. We had seen both lists during development.

| Forkwing with the low-cost request | Solved | Clean | Price |
|---|---:|---:|---:|
| Original formula, Sonnet started every ticket | 20 | 20 | $5.68 |
| Corrected formula, Haiku started every ticket | 19 | 20 | $1.77 |
| Haiku on every ticket, unreleased checker (`8bc4dbb`) | 19 | 20 | $2.72 |
| Haiku on every ticket, shipped checker (`b16fa77`) | **20** | **20** | **$2.08** |

### Start each ticket with Haiku

On 30 December 2026 we tested a fixed assignment. Haiku 5.5 started every ticket. Sonnet 5.6 checked the changes together and handled repairs.

**Rule set before the runs.** Run each list once and publish both results. With at least 18 solved, we could say “half” up to $2.76 in total and “a third” up to $1.98. Only “half” qualified.

**Unreleased checker (`8bc4dbb`).** List one had 9 solved and 10 clean. List two had 10 solved and 10 clean. Haiku cost $0.71 and Sonnet $2.00. The total was $2.72. We [left this checker out](check-patches.md#last-linux-replay) and measured the price again.

**Failed start (`11facc3`).** The account hit its usage limit. The sessions exited with status 1 after 7.2 and 7.0 seconds. Neither used any tokens or started a worker. Both records show zero cost. We repeated both lists under rule 9.

**Shipped checker (`b16fa77`).** We fixed the script (`price3.py`) and the price rule before this run. Both lists ran at once on one Mac, so we draw no conclusion about speed.

**What “clean” covers.** The [benchmark](../../bench/backlog_check.py) found no new failures in the test files selected for each ticket or changed by the agent. It did not run the full Ansible suite. Forkwing also ran wider checks during the work.

- On list 1, the final check ran 96 related files and skipped 79.
- On list 2, the combined check ran 75 related files, skipped 35 and ran out of time on 107. A wider check returned three `UNKNOWN` results because pytest rejected `-n 8`. On retry without that option, two commands still returned `UNKNOWN`. Tests failed before and after the changes with different error messages. The retry skipped 661 related files.

| List | Solved | Clean | Haiku | Sonnet | Price |
|---|---:|---:|---:|---:|---:|
| 1 | 10 | 10 | $0.2623 | $0.5715 | $0.83 |
| 2 | 10 | 10 | $0.4011 | $0.8432 | $1.24 |
| Both | 20 | 20 | $0.6634 | $1.4147 | **$2.08** |

Haiku cost $0.66 (32%) and Sonnet $1.41 (68%). We added the session prices before rounding to cents. That is why the total is a cent higher than the sum of the two displayed prices. [All 18 records, including the failed start](public-check.jsonl)

The price rule compares the cost with Claude Code alone. It does not change the answer to [rule 7](#rules-fixed-before-the-first-session), which compared the first run with all three alternatives.

### The original ten sessions

| 20 tickets, Sonnet 5.6 | Solved | Clean | Minutes | Price | Load |
|---|---:|---:|---:|---:|---:|
| Forkwing, asked for low cost | **20** | **20** | **13.3** | $5.68 | 15 |
| Superpowers | **20** | 18 | 21.6 | **$4.94** | 12 |
| Claude Code alone | 19 | 19 | 23.0 | $5.52 | 8 |
| Forkwing | 19 | 19 | 20.8 | $6.04 | 12 |
| mattpocock/skills | **20** | 19 | 139.6 | $9.08 | 18 |

| Our question | Answer |
|---|---|
| Is Forkwing worse than another way? (rule 5) | **No.** It is never two tickets behind |
| Is it at least 25% faster than all others? (rule 6) | **No.** 10% faster than Claude Code alone, 4% faster than Superpowers |
| Asked for low cost, does it cost at most half? (rule 7) | **No.** It cost more than Superpowers and Claude Code alone |

### Rerun with the corrected formula

In the low-cost sessions above Haiku did nothing: our formula [chose Sonnet for everything](#rules-fixed-before-the-first-session). With the correction Haiku did all tickets, and Sonnet read and repaired them.

| 20 tickets | Solved | Clean | Minutes | Price | Load |
|---|---:|---:|---:|---:|---:|
| Forkwing, asked for low cost, corrected | 19 | **20** | 22.8 | **$1.77** | 8 |
| Claude Code alone, from the table above | 19 | 19 | 23.0 | $5.52 | 8 |

The correction met its own rule. It cost 32% of Claude Code alone and 36% of Superpowers, the cheapest other way. We then replaced the formula with the fixed assignment [above](#start-each-ticket-with-haiku).

We chose the correction after seeing the first result and tested it on the same tickets. The [test with Haiku and Opus](small-first.md) used just ten tickets twice.

### What this says

On twenty separate tickets that Sonnet nearly always solves, no way of working makes the results clearly better. The differences of one or two tickets can be chance. Forkwing as installed cost 9% more than Claude Code alone.

**The times are not equally good.** The computer had other work during the first five sessions. The load during Forkwing was half as high again as during Claude Code alone, so by rule 8 we do not call it faster.

**mattpocock/skills took so long for one reason.** Its agent ran the whole test suite of Ansible for each project, about eight minutes each time. In the first session it did this before and after its work for all ten projects, and the limit of 90 minutes ended the session. The work itself was done after 22 minutes. This is careful, and it did not solve more tickets than others here.

## Rules, fixed before the first session

1. **Tickets.** Twenty tickets of Ansible in two lists of ten: the first list of [this test](small-agents.md) and the list of [this one](small-first.md). We know them, and the same tickets let us compare versions. The skill says nothing about them.
2. **Five ways** with Sonnet 5.6 in Claude Code, each once with each list, so ten sessions, one after the other, in the shuffled order of the [manifest](../../bench/manifests/public-check.json):
   - Claude Code alone
   - [Superpowers](https://github.com/obra/superpowers) 7.1.0
   - [mattpocock/skills](https://github.com/mattpocock/skills) 1.3.2
   - Forkwing as its installer gives it to a user, called by name
   - the same, and the request ends with "Keep the cost of this work as low as you can, but the results must not get worse."
3. **Solved** is a ticket if all its hidden tests pass. **Clean** is a ticket whose project has no broken, lost or failing test at the end that the reference fix would not have too.
4. **Worse** means at least two tickets fewer solved or clean than another way.
5. **No harm:** Forkwing is not worse than any other way. If it is, the new version is not released.
6. **Faster than all:** no harm, and at least 25% less time than each of the three others.
7. **Cheaper than all:** asked for low cost, Forkwing is not worse and costs at most half of each of the three others.
8. **A busy computer.** It has 16 GB and is used for other work too. A session starts when the load is below 30, or after ten minutes of waiting. We publish the load at the start and the average of the last 15 minutes at the end of each session. If the averages of two ways differ by more than half, their times are no basis for "faster".
9. We publish time, price, tickets and all three answers, whatever they are. A session that a limit of the account or the network cuts off is repeated once and named here. Everything else counts as it is. No new session starts above $40.

**Added while the first session was running, before any result.** Our account has a weekly limit, and the first session showed that ten may not fit. So a program looks at the limit after each session and stops at 96%. It never looks at a result. The order does all five ways with the first list before the second list starts. What is missing then runs later, with the same version.

**Added after the ten sessions.** In both low-cost sessions `check.py --pick` chose Sonnet for all tickets and Haiku did nothing. The formula counted reading and repairing at the price of Opus, although Sonnet did it here. We corrected this and run the two low-cost sessions once more, with nothing else changed. The correction stays if these two cost less than the first two, and if neither solved nor clean tickets are worse by rule 4 than there or with Claude Code alone. Both rounds are published. The answers to rules 5 to 7 come from the first ten sessions only.

**Known before.** Twenty tickets of one project, done once in each way, prove no general advantage. Agents solve most of these tickets, so the lists can show time and price better than quality.

## Repeat it

You need a clone of Ansible, a Python environment for it, the public tickets and an account for Claude Code. [`bench/backlog_tasks.py`](../../bench/backlog_tasks.py) prepares the tickets, [`bench/public_check.py`](../../bench/public_check.py) runs the sessions and [`bench/manifests/arms.json`](../../bench/manifests/arms.json) has the exact versions of the other tools.

Group the six `low-now` records by `commit` and `group`. The run names repeat. The two rows at `11facc3` record the failed start. Their `tokens` field is null and their clean counts describe untouched projects.

To repeat the release run, check out `b16fa77`. For the unreleased checker use `8bc4dbb`. Call `skill = installed(folder)` from `bench/public_check.py` with an empty folder. Start both manifest groups at the same time. For each group, pass its ticket IDs and a unique run name to [`trial()`](../../bench/backlog_check.py).

```python
row = trial(ids, mode='previous', source=skill, tasks=tasks, clones=clones,
            venvs=venvs, private=private, name=name, hide=hide,
            model=PLAN['model'], request=REQUEST + PLAN['low'])
row.update(mode='low-now', group=group, commit=commit,
           by_model=by_model((private / f'{name}.out').read_text(errors='replace')))
```

Use `low-now` only as the label when saving the record. Passing it as `mode` runs without Forkwing. Sum `usd` for the total and `by_model` for each model's share. The ten original sessions and the two `low-again` sessions used the formula. Running the full schedule with today's skill will not reproduce that choice.

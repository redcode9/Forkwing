# Public tickets, five ways of working

We did not write these tickets and we do not judge them. They are real bugs and wishes from [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) by Scale AI, and its hidden tests decide what counts as solved. But we ran the sessions ourselves. Nobody else has repeated them yet, so this is a public test and not an independent one. [Repeat it](#repeat-it) and tell us if you see something else.

## Result

**A third of the price when you ask for low cost, after we repaired a mistake that this test had found. Otherwise no harm, but also no advantage that counts.**

### The ten sessions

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

### The same with the mistake repaired

In the low-cost sessions above Haiku did nothing: our formula [chose Sonnet for everything](#rules-fixed-before-the-first-session). With the correction Haiku did all tickets, and Sonnet read and repaired them.

| 20 tickets | Solved | Clean | Minutes | Price | Load |
|---|---:|---:|---:|---:|---:|
| Forkwing, asked for low cost, corrected | 19 | **20** | 22.8 | **$1.77** | 8 |
| Claude Code alone, from the table above | 19 | 19 | 23.0 | $5.52 | 8 |

By the rule that we had set for it the correction stays: cheaper than before and not worse. It costs 32% of Claude Code alone and 36% of Superpowers, the cheapest other way.

**Read this with care.** We made the correction after we had seen the first result and tried it on the same tickets, so rule 7 stays answered with no. New tickets have to confirm it. An [earlier test](small-first.md) with Haiku and Opus also came to a third of the price.

[All rows](public-check.jsonl)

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
